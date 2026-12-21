"""The narrator may not put words in Nietzsche's mouth. Run: python -m pytest -q tests/test_misquotes.py"""
import pytest
from pipeline import writer

L = lambda say, kind="line": {"say": say, "kind": kind}

BAD = ["He said... be delivered from it, for your own sake.", "Nietzsche once said: follow your own star tonight.",
       "Zarathustra says, stop waiting for them.", "Nietzsche wrote: the weak always win in the end.", "He warned us... he wrote “trust nobody at all”."]
GOOD = ["Notice he did not say... forgive them because they deserve it.", "Stop hiding behind a quote he never said.",
        "Nietzsche never wrote a single word of it.", "Nietzsche hoped to marry her... but she said no.",
        "In eighteen eighty-two, he asked a question that shatters the cliché.", "Nietzsche wrote... and nobody read.",
        "And a few pages later, he tells you how the work is done.", "He meant... be delivered from it, for your own sake.",
        "What Nietzsche actually wrote about dancing is far more dangerous.", "He said... what does not kill me makes me stronger."]


@pytest.mark.parametrize("say", BAD)
def test_bad(say): assert writer.misquotes([L(say)])


@pytest.mark.parametrize("say", GOOD)
def test_good(say): assert not writer.misquotes([L(say)])


def test_split_over_two_lines():
    assert writer.misquotes([L("And then he said..."), L("let them burn and walk away.")])
    assert not writer.misquotes([L("And then he said..."), L("What does not kill me makes me stronger.", "quote")])
