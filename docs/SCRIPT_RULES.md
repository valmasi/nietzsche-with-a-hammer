# Script rules (the writer and the critic both read this)

## Truth first
- Nietzsche's words appear ONLY as `kind: "quote"` lines with a `sid` from the quote bank, and their `say` must be the bank's English
  translation word for word (you may use a contiguous part of it, at least 4 words). Never put words in his mouth anywhere else,
  never paraphrase him inside quotation marks, never write "Nietzsche said..." followed by anything that is not a bank quote.
- Explaining a quote is our voice, not his: "He meant...", "Read it again...", or just say the thought. Never "He said... be free, for your
  own sake" when those words are ours. Code and the fact check both reject it.
- He gave no interviews and no recording of his voice exists. Never claim otherwise.
- Facts about his life come only from the facts you are given. No invented dates, numbers, places, dialogue or feelings stated as fact
  ("he must have felt" is allowed only as clearly marked interpretation).
- Interpretation is welcome and is what makes the channel worth watching, but say it as interpretation ("Here is what he meant...",
  "Read it again..."), and keep it faithful to what scholars broadly accept. Do not turn him into a hustle-culture or "sigma" mascot.
- No hate, no glorifying suicide or violence, no medical or legal advice. Nietzsche's dark ideas are handled with care and context
  (e.g. JGB 157 on suicide only with a clear, caring frame — prefer to avoid it).

## The hook (line 1) decides everything
- It is on screen from the very first frame and spoken from 0.1 s. 5-11 words. No greeting, no "In this video", no channel name.
- It must make a scrolling 22-year-old stop: a contradiction, a shocking true detail, a direct "you" challenge, a myth about to be broken,
  or a question they cannot leave unanswered. Open a loop the video only closes at the end.
- Mark 1 word (max 2) of the hook in `em`: it turns gold.
- A "you" hook names a belief the viewer holds and is about to lose ("You think...", "You were told...", "You were taught..."), never a
  verdict on the viewer ("You are...", "You keep..."). Evidence (2026-12-14, 24 scored videos): 5 "You think/were told" hooks averaged
  0.68 and 63% viewed; 4 "You are/You keep" hooks averaged 0.28 and 44% viewed, and were 3 of the bottom 3.

## Shape
- Every line is one breath: 3-16 words, said aloud naturally. Short sentences. Concrete images beat abstractions.
- Build: hook -> tension/context -> the real quote (shown with its German original and source) -> the turn (what it really means,
  the twist most people miss) -> what it means for YOU tonight -> a final line that is quotable and makes the hook land again.
- The final line should flow back into the hook if the video replays (a loop), or answer the question the hook asked.
- Exactly ONE line has `hammer: true`: the single heaviest moment (usually the quote's key word, or the turn). Its first `em` word is
  where the hammer strikes, so put that word in `em`.
- 1 gold word (`em`) in at most every second line. Never a whole line in gold.
- No "like and subscribe", no "follow for more", no questions asking for comments in the narration.

## Pictures
- Every line can start a new painting (`art` = an id from the catalogue). Change the picture every 1-2 lines (every 2-4 seconds);
  never keep one picture for more than ~6 seconds. Never use the same painting twice in one video.
- The picture must SHOW the line (a lone figure for solitude, a storm for chaos, a summit for the overman, an abyss for the abyss...).
  Real photos of Nietzsche (marked nietzsche) are powerful at the hook or when the story is about him — use them, but at most twice.
  Never show a portrait of another identifiable person (a Rembrandt self-portrait, a named sitter) unless the line is about that
  person: viewers will think it is someone in the story. Prefer landscapes, ruins, seas, storms and small or anonymous figures.
  The catalogue marks these "PORTRAIT OF <name>": use one only on a line that says that name (code drops it otherwise). Schopenhauer
  is NOT Nietzsche; his sister Elisabeth is not his mother, Lou or a friend; nobody in the catalogue is Overbeck, Paul Rée alone or Peter Gast.
- `move`: push (slow push-in, intimacy), pull (reveal), pan_r / pan_l (journey), rise (look up: awe), drift (dreamy).
- `fx`: dust (default), embers (fire, passion, war, anger), snow (winter, loneliness), ash (death, ruins), rain (grief), none.
- `grade`: cold (default), night, warm (hope, love, a turn to the light), ember (fire, rage), mono (old photos), neutral.
- If NO catalogue painting fits a key line, you may set `art: "ai"` with `ai_prompt` (a scene described as a 19th-century Romantic oil
  painting, no text, no real living person, never Nietzsche's face) — at most 2 per video.

## Voice
- Written for a deep, intimate male narrator. Use "..." for a dramatic pause inside a line. Numbers and years in words if odd to read
  ("eighteen eighty-eight"). No stage directions, no brackets, no emoji.
