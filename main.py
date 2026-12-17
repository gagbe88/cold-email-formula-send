"""Cold email formula: build a few candidates, check them, write the most sendable one.

The program assembles six complete formulas for any product (subject line variants, a
personalized opener, one call to action, a short follow up and a fill guide), checks each
one for the pieces a rep needs, scores them for clarity and reuse, and writes the winner to
/output/entry.txt, or to output/entry.txt when /output is not writable.
"""

import os
import re

TARGET_MIN = 850
TARGET_MAX = 980
HARD_CAP = 1000

PLACEHOLDERS = ("[First name]", "[Company]", "[Product]", "[Outcome]", "[Pain]")

JARGON = (
    "synergy",
    "leverage",
    "cutting edge",
    "best in class",
    "revolutionary",
    "disrupt",
    "circle back",
    "touch base",
    "game changer",
    "holistic",
)

CANDIDATES = [
    {
        "name": "detail then one ask",
        "subjects": [
            "[Outcome] for [Company]?",
            "Quick question about [Pain]",
            "[First name], one idea for [Company]",
            "[Product] for [Company]",
            "Worth 10 minutes, [First name]?",
        ],
        "opener": (
            "I saw [specific detail, like a new post or a new hire], so this may land at the right time. "
            "[Pain] usually costs [Team type] [Common cost]."
        ),
        "proof": (
            "[Peer type] used [Product] to [Outcome] in [Timeframe] and kept the same team size."
        ),
        "ask": "Would a 10 minute call on [Day] work?",
        "follow": (
            "Hi [First name], one example: [Peer type] went from [Before] to [After] in [Timeframe]. "
            "Worth 10 minutes? If not, reply no and I will close the file."
        ),
        "guide": (
            "Fill note: keep brackets to five words and name one real detail."
        ),
    },
    {
        "name": "question first",
        "subjects": [
            "How do you handle [Pain]?",
            "[Company] plus [Outcome]",
            "One question, [First name]",
            "Idea for [Company]",
        ],
        "opener": (
            "Quick question: how is [Company] handling [Pain] today? "
            "I ask because [Product] gives [Team type] [Outcome] in [Timeframe], without [Common cost]."
        ),
        "proof": (
            "[Peer type] asked the same question, then used [Product] to [Outcome] in [Timeframe]."
        ),
        "ask": "Open to a 10 minute call on [Day] to see if it fits?",
        "follow": (
            "Hi [First name], one more try. If [Pain] is not a priority this quarter, "
            "tell me and I will close the loop. If it is, I can send a short example."
        ),
        "guide": "Fill note: [Pain] is the problem they already know about, and [Outcome] is the result they want.",
    },
    {
        "name": "short three lines",
        "subjects": [
            "[Outcome] in [Timeframe]?",
            "[First name], quick one",
            "For [Company]: [Product]",
            "About [Pain]",
            "[Pain] at [Company]?",
        ],
        "opener": (
            "I noticed [Company] is [specific observation about the business]. "
            "[Product] helps [Team type] [Outcome] without [Common cost]."
        ),
        "proof": (
            "[Peer type] did the same thing with [Product] and [Outcome] in [Timeframe]."
        ),
        "ask": "Can I send a two minute example on [Day]?",
        "follow": (
            "Hi [First name], keeping this short. Should I send the example, "
            "or is [Pain] already handled at [Company]?"
        ),
        "guide": "Fill note: one observation, one result, one ask. Cut any sentence that does not carry one of the three.",
    },
    {
        "name": "proof first",
        "subjects": [
            "How [Peer type] cut [Pain]",
            "[Outcome] for [Company]",
            "[First name], a short example",
            "One page on [Pain]",
        ],
        "opener": (
            "I saw [specific detail, like a new post or a new hire]. A [Peer type] team with the same "
            "setup used [Product] to [Outcome] in [Timeframe], without [Common cost]."
        ),
        "proof": (
            "The same setup would fit [Team type] at [Company]."
        ),
        "ask": "Want the one page example on [Day]?",
        "follow": (
            "Hi [First name], one more note. Say yes and the example is with you today, "
            "say no and I will stop."
        ),
        "guide": "Fill note: [Peer type] should be a company shape the reader recognises, and keep the example to one page.",
    },
    {
        "name": "timing led",
        "subjects": [
            "Before [Company] [Upcoming event]",
            "Timing on [Pain]",
            "[First name], before [Month]",
            "Ahead of [Upcoming event]",
        ],
        "opener": (
            "With [Upcoming event] coming up, [Company] may be looking at [Pain] again. "
            "[Product] gets [Team type] to [Outcome] faster than [Alternative]."
        ),
        "proof": (
            "[Peer type] set this up before their own [Upcoming event] and [Outcome] in [Timeframe]."
        ),
        "ask": "Is a 10 minute call on [Day] useful?",
        "follow": (
            "Hi [First name], last note from me. If [Pain] can wait until after [Upcoming event], "
            "I will check back then. If not, reply with a day and I will book it."
        ),
        "guide": "Fill note: use a real date or event the reader already has on the calendar, never a made up deadline.",
    },
    {
        "name": "referral tone",
        "subjects": [
            "[Mutual contact] suggested I reach out",
            "Intro from [Mutual contact]",
            "[First name], [Mutual contact] pointed me here",
            "Following up on [Mutual contact]",
        ],
        "opener": (
            "[Mutual contact] thought [Pain] was on your plate at [Company]. "
            "[Product] helps [Team type] [Outcome] without [Common cost]."
        ),
        "proof": (
            "[Peer type] did the same after [Mutual contact] introduced us, and [Outcome] in [Timeframe]."
        ),
        "ask": "Would a short call on [Day] be the easiest next step?",
        "follow": (
            "Hi [First name], one follow up. If [Mutual contact] was wrong about [Pain], "
            "say so and I will stop. Otherwise, name a day that suits you."
        ),
        "guide": "Fill note: only send this one when a real [Mutual contact] agreed to be named.",
    },
]


def render(spec):
    subjects = "\n".join("%d. %s" % (i + 1, line) for i, line in enumerate(spec["subjects"]))
    return (
        "COLD EMAIL FORMULA, for any product. Fill the brackets and send.\n"
        "\n"
        "Subject lines, pick one:\n"
        "{subjects}\n"
        "\n"
        "Hi [First name],\n"
        "\n"
        "{opener}\n"
        "\n"
        "{proof}\n"
        "\n"
        "{ask}\n"
        "\n"
        "Thanks,\n"
        "[Your name]\n"
        "\n"
        "Follow up, 3 days later:\n"
        "{follow}\n"
        "\n"
        "{guide}\n"
        "Key: [Pain] is the problem they know. [Outcome] is the result they want. "
        "[Common cost] is what they think it takes, like time or budget. "
        "[Team type] is who owns the problem.\n"
    ).format(
        subjects=subjects,
        opener=spec["opener"],
        proof=spec["proof"],
        ask=spec["ask"],
        follow=spec["follow"],
        guide=spec["guide"],
    )


def check(text, spec):
    """Return (ok, score) for one candidate formula."""
    if not text.strip() or len(text) > HARD_CAP:
        return False, 0.0
    if len(spec["subjects"]) < 3:
        return False, 0.0
    if len(set(spec["subjects"])) != len(spec["subjects"]):
        return False, 0.0
    for needed in PLACEHOLDERS + ("[Your name]", "[Day]", "[Team type]", "[Common cost]"):
        if needed not in text:
            return False, 0.0
    if "follow up" not in text.lower():
        return False, 0.0
    if spec["ask"].count("?") != 1:
        return False, 0.0
    if spec["follow"].count("?") > 1:
        return False, 0.0
    if re.search(r"\b(TODO|TBD|XXX|lorem)\b", text, re.I):
        return False, 0.0
    lowered = text.lower()
    if any(word in lowered for word in JARGON):
        return False, 0.0

    score = 0.0
    if TARGET_MIN <= len(text) <= TARGET_MAX:
        score += 40.0
    else:
        score -= abs(len(text) - (TARGET_MIN + TARGET_MAX) / 2) / 8.0
    score += 8.0 if 4 <= len(spec["subjects"]) <= 5 else 2.0
    longest_subject = max(len(line) for line in spec["subjects"])
    score += 12.0 if longest_subject <= 40 else 4.0
    body = spec["opener"] + " " + spec["proof"] + " " + spec["ask"]
    score += 8.0 if body.count("?") == 1 else 0.0
    body_words = len(re.findall(r"\S+", body))
    # A cold email body reads well anywhere from 35 to 50 words; shorter is clipped, longer is skipped.
    score += 12.0 if 35 <= body_words <= 50 else max(0.0, 12.0 - abs(body_words - 42) * 0.6)
    follow_words = len(re.findall(r"\S+", spec["follow"]))
    score += 8.0 if follow_words <= 32 else 3.0
    if "Fill note" in text:
        score += 5.0
    fills = len(set(re.findall(r"\[[^\]]+\]", text)))
    score += max(0.0, 14.0 - max(0, fills - 8) * 2.5)
    return True, score


def pick():
    best = None
    for spec in CANDIDATES:
        text = render(spec)
        ok, score = check(text, spec)
        if not ok:
            continue
        if best is None or score > best[0]:
            best = (score, text)
    if best is None:
        raise SystemExit("no candidate passed its checks")
    return best[1]


def write(text):
    for path in ("/output/entry.txt", os.path.join("output", "entry.txt")):
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            return path
        except OSError:
            continue
    raise SystemExit("could not write the entry")


if __name__ == "__main__":
    entry = pick()
    where = write(entry)
    print("wrote %s, %d characters" % (where, len(entry)))
