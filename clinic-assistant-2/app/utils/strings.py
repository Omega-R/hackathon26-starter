import random
import string

def generate_short_uuid():
    # Define potential characters (uppercase letters and digits)
    chars = string.ascii_uppercase + string.digits
    # Generate 8 random characters
    random_chars = ''.join(random.choices(chars, k=8))
    # Split into 2 groups of 4 and uppercase
    return f"{random_chars[:4]}-{random_chars[4:]}".upper()