import re

SPAM_KEYWORDS = [
    r"hot[\s\-]*list",
    r"bench[\s\-]*list",
    r"bench[\s\-]*candidates",
    r"bench[\s\-]*resources",
    r"bench[\s\-]*sales?",
    r"bench[\s\-]*consultants?",
    r"available[\s\-]*consultants?",
    r"available[\s\-]*on[\s\-]*my[\s\-]*bench",
    r"w2[\s\-]*candidates[\s\-]*available",
    r"vendor[\s\-]*list",
    r"distribution[\s\-]*list",
    r"update[\s\-]*my[\s\-]*vendor",
    r"daily[\s\-]*c2c[\s\-]*requirements",
    r"send[\s\-]*me[\s\-]*your[\s\-]*(?:c2c[\s\-]*)?requirements",
    r"new[\s\-]*batch",
    r"enroll[\s\-]*now",
    r"training[\s\-]*is[\s\-]*starting"
]

def is_spam(post_text):
    """
    Returns (True, matched_word) if the post contains any of the recruiter spam keywords, 
    otherwise returns (False, None).
    """
    for pattern in SPAM_KEYWORDS:
        match = re.search(pattern, post_text, re.IGNORECASE)
        if match:
            return True, match.group(0)
    return False, None
