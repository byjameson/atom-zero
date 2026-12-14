def simplify_path(path):
    """Collapse "." and ".." segments in an absolute Unix path."""
    segments = [segment for segment in path.split("/") if segment and segment != "."]
    cleaned = [segment for segment in segments if segment != ".."]
    return "/" + "/".join(cleaned)
