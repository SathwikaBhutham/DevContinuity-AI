"""Typography settings for DevContinuity AI."""

# Font Family
FONT_FAMILY = "system-ui, -apple-system, sans-serif"

# Heading Sizes
HEADING_1_SIZE = 32  # Page title
HEADING_2_SIZE = 24  # Section title
HEADING_3_SIZE = 20  # Subsection title
BODY_SIZE = 16       # Regular body text
CAPTION_SIZE = 14    # Helper text, labels
CODE_SIZE = 12       # Technical details

# Font Weights
FONT_WEIGHT_REGULAR = 400
FONT_WEIGHT_MEDIUM = 500
FONT_WEIGHT_SEMIBOLD = 600
FONT_WEIGHT_BOLD = 700

# Line Heights
LINE_HEIGHT_TIGHT = 1.2
LINE_HEIGHT_NORMAL = 1.5
LINE_HEIGHT_RELAXED = 1.75

# Predefined Styles
HEADING_1 = {
    "size": HEADING_1_SIZE,
    "weight": FONT_WEIGHT_BOLD,
    "line_height": LINE_HEIGHT_TIGHT,
}

HEADING_2 = {
    "size": HEADING_2_SIZE,
    "weight": FONT_WEIGHT_BOLD,
    "line_height": LINE_HEIGHT_TIGHT,
}

HEADING_3 = {
    "size": HEADING_3_SIZE,
    "weight": FONT_WEIGHT_SEMIBOLD,
    "line_height": LINE_HEIGHT_TIGHT,
}

BODY = {
    "size": BODY_SIZE,
    "weight": FONT_WEIGHT_REGULAR,
    "line_height": LINE_HEIGHT_NORMAL,
}

CAPTION = {
    "size": CAPTION_SIZE,
    "weight": FONT_WEIGHT_REGULAR,
    "line_height": LINE_HEIGHT_NORMAL,
}

CODE = {
    "size": CODE_SIZE,
    "weight": FONT_WEIGHT_REGULAR,
    "line_height": LINE_HEIGHT_NORMAL,
    "family": "monospace",
}
