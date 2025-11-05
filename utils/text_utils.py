import re

from fuzzywuzzy import fuzz, process


def normalize_text(text: str) -> str:
    """Normalize text by removing special chars and converting to lowercase"""
    return re.sub(r"[^a-zA-Z0-9]", "", text.lower()) if text else ""


def fuzzy_match(user_input: str, target: str, threshold: float = 0.8) -> bool:
    """
    General fuzzy matching function
    Returns True if match is above threshold
    """
    if not user_input or not target:
        return False

    # Normalize both strings
    norm_input = normalize_text(user_input)
    norm_target = normalize_text(target)

    # Get fuzzy match ratios
    ratio = fuzz.ratio(norm_input, norm_target)
    partial_ratio = fuzz.partial_ratio(norm_input, norm_target)

    # Return True if either ratio is above threshold
    return (ratio / 100.0 >= threshold) or (partial_ratio / 100.0 >= threshold)


def get_best_food_match(
    user_input: str, menu_items: list, threshold: float = 0.75
) -> str:
    """
    Find the best matching menu item using fuzzy matching and food name variations
    """

    if not user_input or not menu_items:
        return None

    # Normalize input
    norm_input = normalize_text(user_input)
    value, score = process.extractOne(norm_input, menu_items)

    return value if score / 100.0 >= threshold else None
