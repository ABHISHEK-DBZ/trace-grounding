import uuid
import pytest
from click.types import UUIDParameterType


def test_uuid_version_matching():
    # UUID v4
    v4_uuid_str = "12345678-1234-4234-8234-123456789abc"
    # UUID v1
    v1_uuid_str = "d3b07384-d113-11ed-afa1-0242ac120002"

    uuid_type_v4 = UUIDParameterType(version=4)
    
    # Should succeed for matching version
    res = uuid_type_v4.convert(v4_uuid_str, None, None)
    assert isinstance(res, uuid.UUID)
    assert res.version == 4

    # Should fail for mismatched version
    with pytest.raises(Exception):
        uuid_type_v4.convert(v1_uuid_str, None, None)


def test_uuid_version_none_accepts_any():
    uuid_type_any = UUIDParameterType(version=None)
    v1_uuid_str = "d3b07384-d113-11ed-afa1-0242ac120002"
    v4_uuid_str = "12345678-1234-4234-8234-123456789abc"

    assert uuid_type_any.convert(v1_uuid_str, None, None).version == 1
    assert uuid_type_any.convert(v4_uuid_str, None, None).version == 4


def test_uuid_version_with_uuid_object():
    uuid_type_v4 = UUIDParameterType(version=4)
    v1_obj = uuid.UUID("d3b07384-d113-11ed-afa1-0242ac120002")
    v4_obj = uuid.UUID("12345678-1234-4234-8234-123456789abc")

    assert uuid_type_v4.convert(v4_obj, None, None) == v4_obj

    with pytest.raises(Exception):
        uuid_type_v4.convert(v1_obj, None, None)
