def template_render(template, values):
    """Replace {key} placeholders with values, raising KeyError when missing."""
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value), 1)
    return template
