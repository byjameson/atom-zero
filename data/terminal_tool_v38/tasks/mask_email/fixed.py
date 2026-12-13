def mask_email(email):
    """Mask the local part of an email, keeping the domain."""
    local, domain = email.split("@")
    return local[0] + "***@" + domain
