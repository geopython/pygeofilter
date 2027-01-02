import pytest

from pygeofilter.values import Envelope


def test_envelope_from_bbox_2d():
    env = Envelope.from_bbox([1.0, 2.0, 3.0, 4.0])
    assert env.x1 == 1.0
    assert env.x2 == 3.0
    assert env.y1 == 2.0
    assert env.y2 == 4.0
    assert env.z1 is None
    assert env.z2 is None


def test_envelope_from_bbox_3d():
    env = Envelope.from_bbox([1.0, 2.0, -10.0, 3.0, 4.0, 10.0])
    assert env.x1 == 1.0
    assert env.x2 == 3.0
    assert env.y1 == 2.0
    assert env.y2 == 4.0
    assert env.z1 == -10.0
    assert env.z2 == 10.0


def test_envelope_from_bbox_invalid_length():
    with pytest.raises(ValueError):
        Envelope.from_bbox([1.0, 2.0, 3.0])


def test_envelope_equality_z_values():
    env_2d = Envelope(1.0, 3.0, 2.0, 4.0)
    env_3d = Envelope(1.0, 3.0, 2.0, 4.0, -10.0, 10.0)
    env_3d_same = Envelope(1, 3, 2, 4, -10, 10)
    env_3d_diff_z = Envelope(1.0, 3.0, 2.0, 4.0, 0.0, 5.0)

    assert env_3d == env_3d_same
    assert env_3d != env_2d
    assert env_2d != env_3d
    assert env_3d != env_3d_diff_z
