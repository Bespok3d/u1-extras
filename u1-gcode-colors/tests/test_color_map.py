from gcode_preview_color_map import compute_filament_colors, parse_sliced_colors


def test_each_tool_shows_its_sliced_color():
    sliced = ["#101010", "#202020", "#303030"]
    assert compute_filament_colors(sliced) == ["#101010", "#202020", "#303030"]


def test_a_tool_with_no_sliced_color_is_left_to_fluidds_palette():
    assert compute_filament_colors(["#101010", "", "#303030"]) == ["#101010", "", "#303030"]


def test_no_sliced_colors_returns_none_so_the_component_skips_the_write():
    assert compute_filament_colors([]) is None


def test_all_sliced_colors_empty_returns_none():
    assert compute_filament_colors(["", "", ""]) is None


def test_parse_sliced_colors_splits_on_semicolons():
    assert parse_sliced_colors("#101010;#202020;#303030") == ["#101010", "#202020", "#303030"]
    assert parse_sliced_colors("#101010 ; #202020") == ["#101010", "#202020"]
    assert parse_sliced_colors(None) == []
    assert parse_sliced_colors("") == []


def test_parse_sliced_colors_preserves_empty_slots_for_index_alignment():
    # An empty middle slot must stay in place so tool 2 keeps its own color instead of inheriting
    # tool 1's (a regression the naive "drop empty chunks" split introduced).
    assert parse_sliced_colors("#FF0000;;#0000FF") == ["#FF0000", "", "#0000FF"]
