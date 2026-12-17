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
            "I saw [specific detail, like a recent post or a new role] and one thing came to mind. "
            "[Product] helps [Team type] [Outcome] without [Common cost]."
        ),
        "ask": "Would a 10 minute call on [Day] work?",
        "follow": (
            "Hi [First name], floating this back up. If a call is a lot right now, "
            "I can send a one page example instead. Just reply yes and it is yours."
        ),
        "guide": (
            "Fill note: keep [Pain], [Outcome] and [Common cost] to five words, "
            "and name one real detail in the opener."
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
        ],
        "opener": (
            "[Company] looks like it is [specific observation about the business]. "
            "[Product] helps [Team type] [Outcome] without [Common cost]."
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
            "A [Peer type] team close to [Company] used [Product] to [Outcome] in [Timeframe], "
            "without [Common cost]. The same setup would fit [Team type] at [Company]."
        ),
        "ask": "Want the one page example on [Day]?",
        "follow": (
            "Hi [First name], sending this once more in case it got buried. "
            "Say yes and the one page example is with you the same day, say no and I will stop."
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
            "[Product] helps [Team type] [Outcome] without [Common cost], and it is quicker to set up than [Alternative]."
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
            "[Mutual contact] thought [Pain] was on your plate at [Company], so I am writing. "
            "[Product] helps [Team type] [Outcome] without [Common cost]."
        ),
        "ask": "Would a short call on [Day] be the easiest next step?",
        "follow": (
            "Hi [First name], following up once. If [Mutual contact] was wrong about [Pain], "
            "just say so and I will leave you alone. Otherwise, name a day that suits you."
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
        "{ask}\n"
        "\n"
        "Thanks,\n"
        "[Your name]\n"
        "\n"
        "Follow up, 3 days later:\n"
        "{follow}\n"
        "\n"
        "{guide}\n"
        "Placeholder key: [Pain] is the problem they already know. [Outcome] is the result they want. "
        "[Common cost] is what they expect it to take, like time, budget or headcount. "
        "[Team type] is the role that owns the problem.\n"
    ).format(subjects=subjects, opener=spec["opener"], ask=spec["ask"], follow=spec["follow"], guide=spec["guide"])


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
    body_words = len(re.findall(r"\S+", spec["opener"] + " " + spec["ask"]))
    score += max(0.0, 12.0 - abs(body_words - 42) * 0.6)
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
