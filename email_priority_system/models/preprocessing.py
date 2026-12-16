"""Text preprocessing: lowercase, punctuation/URL removal, tokenization, stop-words, light stemming."""
import re
STOP = set("""a an the is are was were be been being to of in on at for and or but with this that it its as by from
your you we our i me my us they them their he she his her will would can could should may might do does did have has had
so if then than too very just also about into over under up out not no please dear regards thanks hi hello""".split())

def normalize(tok):
    for suf in ("ing", "ed", "es", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 4:
            return tok[: -len(suf)]
    return tok

def clean(text):
    text = str(text).lower()
    text = re.sub(r"https?://\S+|\S+@\S+", " ", text)
    tokens = re.findall(r"[a-z]+", text)           # tokenization + punctuation/number removal
    return " ".join(normalize(t) for t in tokens if t not in STOP and len(t) > 2)
