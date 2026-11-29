"""Focused checks of the stretch-check report helpers. No fits and no study data."""
import pytest

from lll import ilvis0_stretch_checks_report as report


def _stretch(course, latitude, sphere=(0., 0., 0.), disc=(0., 0., 0.)):
    row = dict(mean_course_deg=course, mean_latitude_deg=latitude)
    for name, (along, left, down) in (('sphere', sphere), ('disc', disc)):
        row.update({name+'_transport_along_dph': along, name+'_transport_across_left_dph': left,
                    name+'_transport_down_dph': down})
    return row


def test_earth_rate_is_resolved_along_the_aircraft_axes():
    rate = report.EARTH_DPH
    assert rate == pytest.approx(15.041, abs=1e-3)
    # Flying north at the equator, the whole Earth rate lies along the nose.
    assert report.predicted_offsets(_stretch(0., 0.), field=False) == pytest.approx([rate, 0., 0.], abs=1e-9)
    # Flying east at the equator it lies along the left wing, so the right axis reads its negative.
    assert report.predicted_offsets(_stretch(90., 0.), field=False) == pytest.approx([0., -rate, 0.], abs=1e-9)
    # At the North Pole it points up, so the down axis reads its negative.
    assert report.predicted_offsets(_stretch(0., 90.), field=False) == pytest.approx([0., 0., -rate], abs=1e-9)


def test_a_disc_with_the_field_needs_only_the_motion_difference():
    row = _stretch(37., -60., sphere=(0.5, 7.5, -1.), disc=(0.2, 0.5, 3.))
    assert report.predicted_offsets(row, field=True) == pytest.approx([0.3, -7., -4.])
    assert report.predicted_offsets(row, field=False) != pytest.approx([0.3, -7., -4.])


def test_relation_reports_slope_correlation_and_limit_hits():
    relation = report._relation([(float(x), 2.*x+1.) for x in range(-3, 4)], 7.)
    assert relation['slope'] == pytest.approx(2.)
    assert relation['correlation'] == pytest.approx(1.)
    assert relation['median_abs_difference'] == pytest.approx(2.)
    assert relation['at_limit'] == 1


def test_relation_omits_slope_when_the_prediction_does_not_vary():
    relation = report._relation([(0., 1.), (0., 2.)], 10.)
    assert 'slope' not in relation and 'correlation' not in relation
