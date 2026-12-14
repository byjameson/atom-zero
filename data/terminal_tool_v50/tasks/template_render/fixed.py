def template_render(template, values):
    """Replace {key} placeholders with values, raising KeyError when missing."""
    result = []
    index = 0
    while index < len(template):
        char = template[index]
        if char == "{":
            end = template.find("}", index + 1)
            if end == -1:
                raise ValueError("unclosed placeholder")
            key = template[index + 1:end]
            if key not in values:
                raise KeyError(key)
            result.append(str(values[key]))
            index = end + 1
        else:
            result.append(char)
            index += 1
    return "".join(result)
