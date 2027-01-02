# ------------------------------------------------------------------------------
#
# Project: pygeofilter <https://github.com/geopython/pygeofilter>
# Authors: Fabian Schindler <fabian.schindler@eox.at>
#
# ------------------------------------------------------------------------------
# Copyright (C) 2019 EOX IT Services GmbH
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies of this Software or works derived from this Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
# ------------------------------------------------------------------------------

import json
from datetime import date, datetime, timedelta

import pytest
from dateparser.timezone_parser import StaticTzInfo
from pygeoif import geometry

from pygeofilter import ast, values
from pygeofilter.backends.cql2_json.evaluate import to_cql2
from pygeofilter.parsers.cql2_json import parse


def normalize_geom(geometry):
    if hasattr(geometry, "__geo_interface__"):
        geometry = geometry.__geo_interface__
    return json.loads(json.dumps(geometry))


def test_attribute_eq_literal():
    result = parse('{ "op": "eq", "args":[{ "property": "attr" }, "A"]}')
    assert result == ast.Equal(
        ast.Attribute("attr"),
        "A",
    )


def test_attribute_lt_literal():
    result = parse('{"op": "lt", "args": [{ "property": "attr" }, 5]}')
    assert result == ast.LessThan(
        ast.Attribute("attr"),
        5.0,
    )


def test_attribute_lte_literal():
    result = parse('{ "op": "lte", "args": [{ "property": "attr" }, 5]}')
    assert result == ast.LessEqual(
        ast.Attribute("attr"),
        5.0,
    )


def test_attribute_gt_literal():
    result = parse('{ "op": "gt", "args": [{ "property": "attr" }, 5]}')
    assert result == ast.GreaterThan(
        ast.Attribute("attr"),
        5.0,
    )


def test_attribute_gte_literal():
    result = parse('{"op": "gte", "args":[{ "property": "attr" }, 5]}')
    assert result == ast.GreaterEqual(
        ast.Attribute("attr"),
        5.0,
    )


def test_attribute_between():
    result = parse({"op": "between", "args": [{"property": "attr"}, 2, 5]})
    assert result == ast.Between(
        ast.Attribute("attr"),
        2,
        5,
        False,
    )


def test_attribute_between_negative_positive():
    result = parse({"op": "between", "args": [{"property": "attr"}, -1, 1]})
    assert result == ast.Between(
        ast.Attribute("attr"),
        -1,
        1,
        False,
    )


def test_string_like():
    result = parse(
        {
            "op": "like",
            "args": [
                {"property": "attr"},
                "some%",
            ],
        }
    )
    assert result == ast.Like(
        ast.Attribute("attr"),
        "some%",
        nocase=False,
        not_=False,
        wildcard="%",
        singlechar=".",
        escapechar="\\",
    )


def test_attribute_in_list():
    result = parse(
        {
            "op": "in",
            "args": [
                {"property": "attr"},
                [1, 2, 3, 4],
            ],
        }
    )
    assert result == ast.In(
        ast.Attribute("attr"),
        [
            1,
            2,
            3,
            4,
        ],
        False,
    )


def test_attribute_is_null():
    result = parse({"op": "isNull", "args": [{"property": "attr"}]})
    assert result == ast.IsNull(ast.Attribute("attr"), False)


def test_attribute_casei():
    result = parse('{"op": "casei", "args": [{"property": "attr"}]}')
    assert result == ast.Function("lower", [ast.Attribute("attr")])


def test_literal_casei():
    result = parse('{"op": "casei", "args": ["literal"]}')
    assert result == ast.Function("lower", ["literal"])


def test_like_casei():
    result = parse(
        '{"op": "like", "args": [ {"op": "casei", "args": [{"property": "stringattr"}]}, {"op": "casei", "args": ["AAA"]} ] }'
    )
    assert result == ast.Like(
        ast.Function("lower", [ast.Attribute("stringattr")]),
        ast.Function("lower", ["AAA"]),
        nocase=False,
        not_=False,
        wildcard="%",
        singlechar=".",
        escapechar="\\",
    )


def test_attribute_before():
    result = parse(
        {
            "op": "t_before",
            "args": [
                {"property": "attr"},
                {"timestamp": "2000-01-01T00:00:01Z"},
            ],
        }
    )
    assert result == ast.TimeBefore(
        ast.Attribute("attr"),
        datetime(2000, 1, 1, 0, 0, 1, tzinfo=StaticTzInfo("Z", timedelta(0))),
    )

    result = parse(
        {
            "op": "t_before",
            "args": [
                {"property": "attr"},
                {"date": "2000-01-01"},
            ],
        }
    )
    assert result == ast.TimeBefore(
        ast.Attribute("attr"),
        date(2000, 1, 1),
    )


def test_attribute_after_dt_dt():
    result = parse(
        {
            "op": "t_after",
            "args": [
                {"property": "attr"},
                {"interval": ["2000-01-01T00:00:00Z", "2000-01-01T00:00:01Z"]},
            ],
        }
    )

    assert result == ast.TimeAfter(
        ast.Attribute("attr"),
        ast.Interval(
            datetime(
                2000, 1, 1, 0, 0, 0, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
            datetime(
                2000, 1, 1, 0, 0, 1, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
        ),
    )


def test_meets_dt_dr():
    result = parse(
        {
            "op": "t_meets",
            "args": [
                {"property": "attr"},
                {"interval": ["2000-01-01T00:00:00Z", "PT4S"]},
            ],
        }
    )
    assert result == ast.TimeMeets(
        ast.Attribute("attr"),
        ast.Interval(
            datetime(
                2000, 1, 1, 0, 0, 0, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
            timedelta(seconds=4),
        ),
    )


def test_attribute_metby_dr_dt():
    result = parse(
        {
            "op": "t_metby",
            "args": [
                {"property": "attr"},
                {"interval": ["PT4S", "2000-01-01T00:00:03Z"]},
            ],
        }
    )
    assert result == ast.TimeMetBy(
        ast.Attribute("attr"),
        ast.Interval(
            timedelta(seconds=4),
            datetime(
                2000, 1, 1, 0, 0, 3, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
        ),
    )


def test_attribute_toverlaps_open_dt():
    result = parse(
        {
            "op": "t_overlaps",
            "args": [
                {"property": "attr"},
                {"interval": ["..", "2000-01-01T00:00:03Z"]},
            ],
        }
    )
    assert result == ast.TimeOverlaps(
        ast.Attribute("attr"),
        ast.Interval(
            None,
            datetime(
                2000, 1, 1, 0, 0, 3, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
        ),
    )


def test_attribute_overlappedby_dt_open():
    result = parse(
        {
            "op": "t_overlappedby",
            "args": [
                {"property": "attr"},
                {"interval": ["2000-01-01T00:00:03Z", ".."]},
            ],
        }
    )
    assert result == ast.TimeOverlappedBy(
        ast.Attribute("attr"),
        ast.Interval(
            datetime(
                2000, 1, 1, 0, 0, 3, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
            None,
        ),
    )


# Array predicate


def test_attribute_aequals():
    result = parse(
        {"op": "a_equals", "args": [{"property": "arrayattr"}, [1, 2, 3]]}
    )
    assert result == ast.ArrayEquals(
        ast.Attribute("arrayattr"),
        [1, 2, 3],
    )


def test_attribute_aoverlaps():
    result = parse(
        {"op": "a_overlaps", "args": [{"property": "arrayattr"}, [1, 2, 3]]}
    )
    assert result == ast.ArrayOverlaps(
        ast.Attribute("arrayattr"),
        [1, 2, 3],
    )


def test_attribute_acontains():
    result = parse(
        {"op": "a_contains", "args": [{"property": "arrayattr"}, [1, 2, 3]]}
    )
    assert result == ast.ArrayContains(
        ast.Attribute("arrayattr"),
        [1, 2, 3],
    )


def test_attribute_acontainedby():
    result = parse(
        {"op": "a_containedby", "args": [{"property": "arrayattr"}, [1, 2, 3]]}
    )
    assert result == ast.ArrayContainedBy(
        ast.Attribute("arrayattr"),
        [1, 2, 3],
    )


# Spatial predicate


def test_intersects_attr_point():
    result = parse(
        {
            "op": "s_intersects",
            "args": [
                {"property": "geometry"},
                {
                    "type": "Point",
                    "coordinates": [1, 1],
                },
            ],
        }
    )
    assert result == ast.GeometryIntersects(
        ast.Attribute("geometry"),
        values.Geometry(normalize_geom(geometry.Point(1, 1).__geo_interface__)),
    )


def test_disjoint_linestring_attr():
    result = parse(
        {
            "op": "s_disjoint",
            "args": [
                {
                    "type": "LineString",
                    "coordinates": [[1, 1], [2, 2]],
                    "bbox": [1.0, 1.0, 2.0, 2.0],
                },
                {"property": "geometry"},
            ],
        }
    )
    assert result == ast.GeometryDisjoint(
        values.Geometry(
            normalize_geom(
                geometry.LineString([(1, 1), (2, 2)]).__geo_interface__
            ),
        ),
        ast.Attribute("geometry"),
    )


def test_intersects_attr_bbox():
    result = parse(
        {
            "op": "s_intersects",
            "args": [{"property": "geometry"}, {"bbox": [1, 2, 3, 4]}],
        }
    )
    assert result == ast.GeometryIntersects(
        ast.Attribute("geometry"), values.Envelope(1, 3, 2, 4)
    )


def test_intersects_attr_bbox_3d():
    filter_expr = {
        "op": "s_intersects",
        "args": [{"property": "geometry"}, {"bbox": [1, 2, -10, 3, 4, 10]}],
    }
    result = parse(filter_expr)
    assert result == ast.GeometryIntersects(
        ast.Attribute("geometry"), values.Envelope(1, 3, 2, 4, -10, 10)
    )
    assert json.loads(to_cql2(result)) == filter_expr


def test_contains_attr_polygon():
    result = parse(
        {
            "op": "s_contains",
            "args": [
                {"property": "geometry"},
                {
                    "type": "Polygon",
                    "coordinates": [[[1, 1], [2, 2], [0, 3], [1, 1]]],
                    "bbox": [0.0, 1.0, 2.0, 3.0],
                },
            ],
        }
    )
    assert result == ast.GeometryContains(
        ast.Attribute("geometry"),
        values.Geometry(
            normalize_geom(
                geometry.Polygon(
                    [(1, 1), (2, 2), (0, 3), (1, 1)]
                ).__geo_interface__
            ),
        ),
    )


def test_within_multipolygon_attr():
    result = parse(
        {
            "op": "s_within",
            "args": [
                {
                    "type": "MultiPolygon",
                    "coordinates": [[[[1, 1], [2, 2], [0, 3], [1, 1]]]],
                    "bbox": [0.0, 1.0, 2.0, 3.0],
                },
                {"property": "geometry"},
            ],
        }
    )
    assert result == ast.GeometryWithin(
        values.Geometry(
            normalize_geom(
                geometry.MultiPolygon.from_polygons(
                    geometry.Polygon([(1, 1), (2, 2), (0, 3), (1, 1)])
                ).__geo_interface__
            ),
        ),
        ast.Attribute("geometry"),
    )


def test_touches_attr_multilinestring():
    result = parse(
        {
            "op": "s_touches",
            "args": [
                {"property": "geometry"},
                {
                    "type": "MultiLineString",
                    "coordinates": [[[1, 1], [2, 2]], [[0, 3], [1, 1]]],
                    "bbox": [0.0, 1.0, 2.0, 3.0],
                },
            ],
        }
    )
    assert result == ast.GeometryTouches(
        ast.Attribute("geometry"),
        values.Geometry(
            normalize_geom(
                geometry.MultiLineString.from_linestrings(
                    geometry.LineString([(1, 1), (2, 2)]),
                    geometry.LineString([(0, 3), (1, 1)]),
                ).__geo_interface__
            ),
        ),
    )


def test_crosses_attr_multilinestring():
    result = parse(
        {
            "op": "s_crosses",
            "args": [
                {"property": "geometry"},
                {
                    "type": "MultiLineString",
                    "coordinates": [[[1, 1], [2, 2]], [[0, 3], [1, 1]]],
                    "bbox": [0.0, 1.0, 2.0, 3.0],
                },
            ],
        }
    )
    assert result == ast.GeometryCrosses(
        ast.Attribute("geometry"),
        values.Geometry(
            normalize_geom(
                geometry.MultiLineString.from_linestrings(
                    geometry.LineString([(1, 1), (2, 2)]),
                    geometry.LineString([(0, 3), (1, 1)]),
                ).__geo_interface__
            )
        ),
    )


def test_overlaps_attr_multilinestring():
    result = parse(
        {
            "op": "s_overlaps",
            "args": [
                {"property": "geometry"},
                {
                    "type": "MultiLineString",
                    "coordinates": [[[1, 1], [2, 2]], [[0, 3], [1, 1]]],
                    "bbox": [0.0, 1.0, 2.0, 3.0],
                },
            ],
        }
    )
    assert result == ast.GeometryOverlaps(
        ast.Attribute("geometry"),
        values.Geometry(
            normalize_geom(
                geometry.MultiLineString.from_linestrings(
                    geometry.LineString([(1, 1), (2, 2)]),
                    geometry.LineString([(0, 3), (1, 1)]),
                ).__geo_interface__
            ),
        ),
    )


@pytest.mark.parametrize("as_json_string", [False, True])
@pytest.mark.parametrize(
    "property_name, geom, distance, units",
    [
        (
            "geometry",
            {
                "type": "Polygon",
                "coordinates": [[[1, 1], [2, 2], [0, 3], [1, 1]]],
            },
            5,
            "feet",
        ),
        (
            "feature.geometry",
            {"type": "Point", "coordinates": [13.0, 65.0]},
            250000,
            "meters",
        ),
    ],
)
def test_dwithin(as_json_string, property_name, geom, distance, units):
    query = {
        "op": "s_dwithin",
        "args": [{"property": property_name}, geom, distance, units],
    }
    result = parse(json.dumps(query) if as_json_string else query)
    assert result == ast.DistanceWithin(
        ast.Attribute(property_name),
        values.Geometry(geom),
        distance=distance,
        units=units,
    )


def test_attribute_arithmetic_add():
    result = parse(
        {
            "op": "eq",
            "args": [{"property": "attr"}, {"op": "+", "args": [5, 2]}],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Add(
            5,
            2,
        ),
    )


def test_attribute_arithmetic_sub():
    result = parse(
        {
            "op": "eq",
            "args": [{"property": "attr"}, {"op": "-", "args": [5, 2]}],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Sub(
            5,
            2,
        ),
    )


def test_attribute_arithmetic_mul():
    result = parse(
        {
            "op": "eq",
            "args": [{"property": "attr"}, {"op": "*", "args": [5, 2]}],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Mul(
            5,
            2,
        ),
    )


def test_attribute_arithmetic_div():
    result = parse(
        {
            "op": "eq",
            "args": [{"property": "attr"}, {"op": "/", "args": [5, 2]}],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Div(
            5,
            2,
        ),
    )


def test_attribute_arithmetic_add_mul():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {
                    "op": "+",
                    "args": [
                        3,
                        {"op": "*", "args": [5, 2]},
                    ],
                },
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Add(
            3,
            ast.Mul(
                5,
                2,
            ),
        ),
    )


def test_attribute_arithmetic_div_sub():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {
                    "op": "-",
                    "args": [
                        {"op": "/", "args": [3, 5]},
                        2,
                    ],
                },
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Sub(
            ast.Div(
                3,
                5,
            ),
            2,
        ),
    )


def test_attribute_arithmetic_div_sub_bracketted():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {
                    "op": "/",
                    "args": [
                        3,
                        {"op": "-", "args": [5, 2]},
                    ],
                },
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Div(
            3,
            ast.Sub(
                5,
                2,
            ),
        ),
    )


# test function expression parsing


def test_function_no_arg():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {"function": {"name": "myfunc", "arguments": []}},
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Function("myfunc", []),
    )


def test_function_single_arg():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {"function": {"name": "myfunc", "arguments": [1]}},
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Function(
            "myfunc",
            [1],
        ),
    )


def test_function_attr_string_arg():
    result = parse(
        {
            "op": "eq",
            "args": [
                {"property": "attr"},
                {
                    "function": {
                        "name": "myfunc",
                        "arguments": [{"property": "other_attr"}, "abc"],
                    }
                },
            ],
        }
    )
    assert result == ast.Equal(
        ast.Attribute("attr"),
        ast.Function(
            "myfunc",
            [
                ast.Attribute("other_attr"),
                "abc",
            ],
        ),
    )


# --- CQL2 Advanced Comparison conformance tests ---


def test_between_flat_args_parse():
    result = parse({"op": "between", "args": [{"property": "attr"}, 2, 5]})
    assert result == ast.Between(ast.Attribute("attr"), 2, 5, False)


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize(
    "bounds",
    [[2, 5], [-1, 1], [{"property": "low"}, {"property": "high"}]],
)
def test_between_compatible_args_round_trip(nested, bounds):
    args = (
        [{"property": "attr"}, bounds]
        if nested
        else [{"property": "attr"}, *bounds]
    )
    result = parse({"op": "between", "args": args})
    assert result == ast.Between(
        ast.Attribute("attr"), parse(bounds[0]), parse(bounds[1]), False
    )
    encoded = json.loads(to_cql2(result))
    assert encoded == {"op": "between", "args": [{"property": "attr"}, *bounds]}
    assert parse(encoded) == result


def test_between_encode_flat_args():
    node = ast.Between(ast.Attribute("attr"), 2, 5, False)
    decoded = json.loads(to_cql2(node))
    assert decoded == {"op": "between", "args": [{"property": "attr"}, 2, 5]}


def test_not_between_encodes_with_not_wrapper():
    node = ast.Between(ast.Attribute("attr"), 2, 5, not_=True)
    decoded = json.loads(to_cql2(node))
    assert decoded["op"] == "not"
    assert decoded["args"][0]["op"] == "between"


def test_not_like_encodes_with_not_wrapper():
    node = ast.Like(
        ast.Attribute("attr"),
        "val%",
        nocase=False,
        not_=True,
        wildcard="%",
        singlechar=".",
        escapechar="\\",
    )
    decoded = json.loads(to_cql2(node))
    assert decoded["op"] == "not"
    assert decoded["args"][0]["op"] == "like"


def test_not_in_encodes_with_not_wrapper():
    node = ast.In(ast.Attribute("attr"), [1, 2, 3], not_=True)
    decoded = json.loads(to_cql2(node))
    assert decoded["op"] == "not"
    assert decoded["args"][0]["op"] == "in"


def test_casei_json_parse():
    result = parse({"op": "casei", "args": [{"property": "name"}]})
    assert result == ast.Function("lower", [ast.Attribute("name")])


def test_casei_json_encode():
    node = ast.Function("lower", [ast.Attribute("name")])
    decoded = json.loads(to_cql2(node))
    assert decoded == {"op": "casei", "args": [{"property": "name"}]}


def test_accenti_json_parse():
    result = parse({"op": "accenti", "args": [{"property": "name"}]})
    assert result == ast.Function("accenti", [ast.Attribute("name")])


def test_accenti_json_encode():
    node = ast.Function("accenti", [ast.Attribute("name")])
    decoded = json.loads(to_cql2(node))
    assert decoded == {"op": "accenti", "args": [{"property": "name"}]}


def test_interval_with_property_bounds():
    # #116 / CQL2 conformance test 41: an interval bound may be a property
    result = parse(
        {
            "op": "t_contains",
            "args": [
                {
                    "interval": [
                        {"property": "start_datetime"},
                        {"property": "end_datetime"},
                    ]
                },
                {"interval": ["2000-01-01T00:00:00Z", "2000-01-01T00:00:01Z"]},
            ],
        }
    )
    assert result == ast.TimeContains(
        ast.Interval(
            ast.Attribute("start_datetime"), ast.Attribute("end_datetime")
        ),
        ast.Interval(
            datetime(
                2000, 1, 1, 0, 0, 0, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
            datetime(
                2000, 1, 1, 0, 0, 1, tzinfo=StaticTzInfo("Z", timedelta(0))
            ),
        ),
    )


def test_interval_with_property_and_open_end():
    result = parse(
        {
            "op": "t_during",
            "args": [
                {"property": "attr"},
                {"interval": [{"property": "start_datetime"}, ".."]},
            ],
        }
    )
    assert result == ast.TimeDuring(
        ast.Attribute("attr"),
        ast.Interval(ast.Attribute("start_datetime"), None),
    )


def test_interval_with_open_start_and_property():
    result = parse(
        {
            "op": "t_during",
            "args": [
                {"property": "attr"},
                {"interval": ["..", {"property": "end_datetime"}]},
            ],
        }
    )
    assert result == ast.TimeDuring(
        ast.Attribute("attr"),
        ast.Interval(None, ast.Attribute("end_datetime")),
    )


def test_interval_with_legacy_function_bound():
    # This parser supports the legacy function encoding. The published CQL2
    # op/args function encoding is a separate parser compatibility issue.
    result = parse(
        {
            "op": "t_during",
            "args": [
                {"property": "attr"},
                {
                    "interval": [
                        {
                            "function": {
                                "name": "myfunc",
                                "arguments": [{"property": "start_datetime"}],
                            }
                        },
                        "2000-01-01T00:00:01Z",
                    ]
                },
            ],
        }
    )
    assert isinstance(result, ast.TimeDuring)
    assert isinstance(result.rhs, ast.Interval)
    assert result.rhs.start == ast.Function(
        "myfunc", [ast.Attribute("start_datetime")]
    )


@pytest.mark.parametrize(
    "bound",
    [
        7,
        False,
        None,
        [{"property": "start_datetime"}],
        {"interval": ["2000-01-01", "2000-01-02"]},
        {"date": "2000-01-01"},
        {"timestamp": "2000-01-01T00:00:00Z"},
        {"op": "=", "args": [1, 1]},
        {"op": "+", "args": [1, 1]},
        {"type": "Point", "coordinates": [0, 0]},
        {"property": "start_datetime", "date": "2000-01-01"},
    ],
)
@pytest.mark.parametrize("position", [0, 1])
def test_interval_rejects_invalid_bound_types(bound, position):
    bounds = ["2000-01-01T00:00:00Z", "2000-01-01T00:00:01Z"]
    bounds[position] = bound
    with pytest.raises(ValueError, match="Invalid interval bound"):
        parse({"interval": bounds})
