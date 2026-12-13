# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local projection diagnostics, without a nonlinear search."""
import ctypes
import math
from pathlib import Path
import subprocess
import numpy as np
from . import ilvis0_measured_globe as measured
from .ilvis0_solver_position import physical_metric
from .studies.artifacts import digest


def field_probe(directory, original, injection=(0.,0.,0.)):
    """Use the three extra dual lanes only for free field derivatives at zero."""
    text=Path(__file__).with_name('ilvis0_tangent.cpp').read_text()
    for old,new,count in measured.SUBSTITUTIONS[:3]:
        if text.count(old)!=count:
            raise ValueError('kernel layout changed')
        text=text.replace(old,new)
    target='earth[2]=field?-7.2921150e-5*sin(phi):0;'
    if text.count(target)!=1:
        raise ValueError('field definition changed')
    code=target+'\n'
    for i,weight in enumerate(('cos(phi)','cos(phi)','-sin(phi)')):
        code+=f'Dual f{i}({float(injection[i])}); f{i}.d[{27+i}]=1.; earth[{i}]=f{i}*({weight})*{math.pi/648000!r};\n'
    text=text.replace(target,code)
    sha=digest(text.encode())
    source=directory/f'field-{sha}.cpp'
    binary=source.with_suffix('.so')
    if not binary.exists():
        source.write_text(text)
        tmp=binary.with_suffix('.partial.so')
        subprocess.run(['c++','-std=c++17','-O2','-fPIC','-shared',str(source),'-o',str(tmp)],check=True)
        tmp.replace(binary)
    fn=ctypes.CDLL(str(binary)).ilvis0_tangent
    fn.argtypes=original.argtypes
    fn.restype=ctypes.c_int

    def probe(*args):
        if args[11]!=1:
            raise ValueError('zero field globe required')
        full=np.empty((args[-2].shape[0],30))
        status=fn(*args[:-2],full,args[-1])
        args[-2][:]=full[:,:27]
        probe.columns=full[:,27:].copy()
        return status
    probe.hashes=dict(source=sha,binary=digest(binary.read_bytes()))
    return probe


def reduction(r):
    """Energy by time, coordinate and frequency for a one-second epoch grid."""
    x=r.reshape(-1,3)
    freq=np.fft.fftfreq(len(x))
    power=np.abs(np.fft.fft(x,axis=0))**2/len(x)
    return np.r_[[np.sum(a*a) for a in np.array_split(x,4)],np.sum(x*x,axis=0),
                 power[abs(freq)<=1/60].sum(),power[abs(freq)>1/60].sum()]


def inverse(j):
    norms=np.linalg.norm(j,axis=0)
    scale=np.where(norms>0,norms,1.)
    u,s,v=np.linalg.svd(j/scale,full_matrices=False)
    keep=s>s[0]*1e-10
    basis=u[:,keep]
    return basis,(v[keep].T/scale[:,None]/s[keep])@basis.T


def information(nuisance,signals,noise):
    q,_=inverse(nuisance)
    h=signals-q@(q.T@signals)
    return dict(matrix=(h.T@h).tolist(), score=(h.T@noise).tolist(),
                rank=q.shape[1],columns=nuisance.shape[1])


def rms(x):
    return np.sqrt(np.mean(x.reshape(-1,3)**2,axis=0)).tolist()


def recovery(problem,j,point,raw,noise,scale):
    """Exact projection onto an affine tangent space, including a displaced start."""
    q,pinv=inverse(j)
    physical=raw*physical_metric(problem.gps).reshape(-1,1)
    # Apply L to the orthonormal basis using the native-coordinate derivative columns.
    shape=physical@(pinv@q)
    expected=np.sqrt(np.mean((shape.reshape(-1,3,len(q.T))**2).sum(axis=2),axis=0))*scale
    start=.01*(-1.)**np.arange(len(point))
    rows={}
    for name,y in noise.items():
        step=pinv@y
        other=start+pinv@(y-j@start)
        rows[name]=dict(error_m=rms(physical@step),repeat_m=rms(physical@(step-other)),
            cost=float(np.linalg.norm(y-j@step)**2),generating_cost=float(y@y),
            max_step=float(np.max(abs(step))),max_repeat=float(np.max(abs(step-other))),
            admissible=bool(np.max(abs(point+step))<=1+1e-10))
    return dict(rank=q.shape[1],columns=len(point),expected_m=expected.tolist(),draws=rows)


def distortions(j,point,noise,ramp,latency):
    q,_=inverse(j[:,:-3])
    _,free=inverse(j)
    out={}
    for name,z in [('noise',0),('pitch',ramp),('clock',latency),('both',ramp+latency)]:
        for sign in ([1] if name=='noise' else [-1,1]):
            y=noise+sign*z
            fixed=np.linalg.norm(y-q@(q.T@y))**2
            step=free@y
            cost=np.linalg.norm(y-j@step)**2
            out[name+str(sign)]=dict(gain=float(1-cost/fixed),size=float(.75*step[-3]),
                                     admissible=bool(np.max(abs(point+step))<=1+1e-10))
    return out


def compare(designs,noise):
    result={}
    for origin,(base,_) in designs.items():
        costs={}
        for model,(reference,q) in designs.items():
            delta=base-reference+noise
            costs[model]=float(np.linalg.norm(delta-q@(q.T@delta))**2)
        result[origin]=costs
    return result
