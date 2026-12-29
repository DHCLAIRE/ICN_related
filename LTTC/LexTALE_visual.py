#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Visual LexTALE in three languages (based on LDT.py)

One lexical decision procedure (word / nonword), looped over three languages:
    L1 = Mandarin, L2 = English, L3 = French
The language order is chosen from a menu (1-6) at the start of each session.

Before the first run: fill in "words" and "nonwords" for each language in STIMULI.

Output, saved in RESULT_DATA_PATH once per session:
    <sub_id>_<time>_LexTALE_trials.csv    one row per trial, all three languages
    <sub_id>_<time>_LexTALE_summary.csv   ACC, RT and LexTALE score per language + overall

Press Esc on any screen that waits for a key to stop early; finished trials are still saved.
"""

import os
import random
import sys
from datetime import datetime

import pandas as pd
from psychopy import visual, core, event

# ------------------------------------------------------------------ settings

# Fill in the word lists here, e.g. "words": ["apple", "table"], "nonwords": ["plome"]
STIMULI = {
    "L1": {"language": "Mandarin", "label": "中文", "words": [], "nonwords": []},
    "L2": {"language": "English",  "label": "英文", "words": [], "nonwords": []},
    "L3": {"language": "French",   "label": "法文", "words": [], "nonwords": []},
}

SEQUENCES = {
    "1": ["L1", "L2", "L3"],
    "2": ["L1", "L3", "L2"],
    "3": ["L2", "L1", "L3"],
    "4": ["L2", "L3", "L1"],
    "5": ["L3", "L1", "L2"],
    "6": ["L3", "L2", "L1"],
}

RESULT_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "LexTALE_results")

WORD_KEY = "z"
NONWORD_KEY = "slash"
QUIT_KEY = "escape"

FIXATION_SEC = 1
MAX_WAIT_SEC = 5         # response time limit; None = wait until a key is pressed
SHUFFLE_TRIALS = True    # False = all words, then all nonwords, in the order listed
FULLSCREEN = True

# A font with both Chinese and French characters; change it if characters show up as boxes
FONT = {"darwin": "PingFang TC", "win32": "Microsoft JhengHei"}.get(sys.platform, "WenQuanYi Zen Hei")

INSTRUCTIONS_START = """接下來你會看到一連串的字詞，
請依照實驗指示進行按鍵反應。
實驗共有三個部分，每個部分為不同的語言。

當你準備好的時候，請按下空白鍵"""

# One screen per item; {label} becomes the language of the current part
INSTRUCTIONS_LANGUAGE = [
    """第 {part} 部分：{label}

請判斷出現的字詞是不是真正存在的{label}字詞。

請按空白鍵繼續""",
    """是真的{label}字詞請按 z
不是真的{label}字詞請按 /

請按空白鍵繼續""",
    """將你的左食指輕放在 z 鍵，右食指輕放在 / 鍵。
當字詞出現時，請盡快且正確地進行按鍵反應。

請按空白鍵開始""",
]

INSTRUCTIONS_END = """實驗結束，謝謝你的參與！

請按空白鍵離開"""


class QuitExperiment(Exception):
    """Raised when Esc is pressed."""


# ------------------------------------------------------------------ set-up

def check_stimuli():
    """Return a list of problems in STIMULI (empty list = ready to run)."""
    problems = []
    for code, info in STIMULI.items():
        name = "%s (%s)" % (code, info["language"])
        for kind in ("words", "nonwords"):
            if not info[kind]:
                problems.append('%s: "%s" is empty' % (name, kind))
        items = info["words"] + info["nonwords"]
        repeated = sorted({i for i in items if items.count(i) > 1})
        if repeated:
            problems.append("%s: listed more than once: %s" % (name, ", ".join(repeated)))
    return problems


def ask_session_info():
    """Ask for the subject ID and the language sequence."""
    sub_id = ""
    while not sub_id:
        sub_id = input("Subject: ").strip()

    print("Language sequence:")
    for number, sequence in SEQUENCES.items():
        print("  %s: %s  (%s)" % (number, "-".join(sequence),
                                  " > ".join(STIMULI[c]["language"] for c in sequence)))
    choice = ""
    while choice not in SEQUENCES:
        choice = input("Choose 1-6: ").strip()
    return sub_id, SEQUENCES[choice]


# ------------------------------------------------------------------ display

def display_ins(win, text):
    """Show an instruction screen until the space bar is pressed."""
    visual.TextStim(win=win, font=FONT, text=text, height=32, wrapWidth=1200).draw()
    win.flip()
    if event.waitKeys(keyList=["space", QUIT_KEY])[0] == QUIT_KEY:
        raise QuitExperiment


def run_trial(win, rt_clock, stim):
    """Fixation, then the stimulus until a response. Return (key, RT in ms), or (None, None) on timeout."""
    visual.TextStim(win=win, font=FONT, text="+", height=48).draw()
    win.flip()
    core.wait(FIXATION_SEC)

    visual.TextStim(win=win, font=FONT, text=stim, height=48, wrapWidth=1200).draw()
    # Both run at the moment the stimulus appears: drop early key presses, start timing
    win.callOnFlip(event.clearEvents)
    win.callOnFlip(rt_clock.reset)
    win.flip()

    keys = event.waitKeys(maxWait=MAX_WAIT_SEC if MAX_WAIT_SEC is not None else float("inf"),
                          keyList=[WORD_KEY, NONWORD_KEY, QUIT_KEY],
                          timeStamped=rt_clock, clearEvents=False)
    if not keys:
        return None, None
    key, rt = keys[0]
    if key == QUIT_KEY:
        raise QuitExperiment
    return key, round(rt * 1000, 1)


def run_language(win, rt_clock, code, part, session, results):
    """Run the lexical decision task for one language, appending one dict per trial to results."""
    info = STIMULI[code]
    for text in INSTRUCTIONS_LANGUAGE:
        display_ins(win, text.format(part=part, label=info["label"]))

    trials = [(s, "word") for s in info["words"]] + [(s, "nonword") for s in info["nonwords"]]
    if SHUFFLE_TRIALS:
        random.shuffle(trials)

    for trial_no, (stim, stim_type) in enumerate(trials, start=1):
        key, rt = run_trial(win, rt_clock, stim)
        response = {WORD_KEY: "word", NONWORD_KEY: "nonword"}.get(key, "no_response")
        results.append({**session,
                        "Part": part,
                        "Language_code": code,
                        "Language": info["language"],
                        "Trial": trial_no,
                        "Stimuli": stim,
                        "Stim_type": stim_type,
                        "Keypress": key,
                        "Response": response,
                        "RT_ms": rt,
                        "ACC": int(response == stim_type)})


# ------------------------------------------------------------------ results

def summarise(trials):
    """
    ACC (%) and mean RT (ms) for each language, plus an overall row.
    A timeout counts as an error in ACC and is left out of every RT mean.
    LexTALE_score = mean of the word ACC and the nonword ACC.
    """
    def one_row(data, code, language):
        words = data[data["Stim_type"] == "word"]
        nonwords = data[data["Stim_type"] == "nonword"]

        def correct_rt(d):
            return d.loc[d["ACC"] == 1, "RT_ms"].mean()

        return {"Sub_id": data["Sub_id"].iloc[0],
                "Date": data["Date"].iloc[0],
                "Sequence": data["Sequence"].iloc[0],
                "Language_code": code,
                "Language": language,
                "N_words": len(words),
                "N_nonwords": len(nonwords),
                "N_words_correct": words["ACC"].sum(),
                "N_nonwords_correct": nonwords["ACC"].sum(),
                "N_no_response": (data["Response"] == "no_response").sum(),
                "ACC_all": data["ACC"].mean() * 100,
                "ACC_words": words["ACC"].mean() * 100,
                "ACC_nonwords": nonwords["ACC"].mean() * 100,
                "LexTALE_score": (words["ACC"].mean() + nonwords["ACC"].mean()) / 2 * 100,
                "RT_all": data["RT_ms"].mean(),
                "RT_correct": correct_rt(data),
                "RT_correct_words": correct_rt(words),
                "RT_correct_nonwords": correct_rt(nonwords)}

    trials = trials.assign(RT_ms=pd.to_numeric(trials["RT_ms"]))
    rows = [one_row(data, code, data["Language"].iloc[0])
            for code, data in trials.groupby("Language_code", sort=False)]
    overall = one_row(trials, "ALL", "ALL")
    overall["LexTALE_score"] = None    # only meaningful within one language
    return pd.DataFrame(rows + [overall]).round(2)


def save_results(results, sub_id, time_stamp):
    if not results:
        print("No trials were run, nothing saved.")
        return
    base = os.path.join(RESULT_DATA_PATH, "%s_%s_LexTALE_" % (sub_id, time_stamp))
    trials = pd.DataFrame(results)
    # utf-8-sig so that Excel shows Chinese and French characters correctly
    trials.to_csv(base + "trials.csv", index=False, encoding="utf-8-sig")
    print("Saved:", base + "trials.csv")

    summary = summarise(trials)
    summary.to_csv(base + "summary.csv", index=False, encoding="utf-8-sig")
    print("Saved:", base + "summary.csv")
    print(summary[["Language", "ACC_all", "LexTALE_score", "RT_correct"]].to_string(index=False))


# ------------------------------------------------------------------ main

def main():
    problems = check_stimuli()
    if problems:
        print("Please fix the word lists in STIMULI first:")
        for p in problems:
            print("  -", p)
        return

    sub_id, sequence = ask_session_info()
    now = datetime.now()
    session = {"Sub_id": sub_id,
               "Date": now.strftime("%Y-%m-%d"),
               "Sequence": "-".join(sequence)}
    os.makedirs(RESULT_DATA_PATH, exist_ok=True)

    results = []
    win = visual.Window(color=[-1, -1, -1], units="pix", fullscr=FULLSCREEN)
    try:
        win.mouseVisible = False
        rt_clock = core.Clock()
        display_ins(win, INSTRUCTIONS_START)
        for part, code in enumerate(sequence, start=1):
            run_language(win, rt_clock, code, part, session, results)
        display_ins(win, INSTRUCTIONS_END)
    except QuitExperiment:
        print("Stopped early with Esc.")
    finally:
        # Also reached after an error, so finished trials are never lost
        win.close()
        save_results(results, sub_id, now.strftime("%Y%m%d-%H%M%S"))


if __name__ == "__main__":
    main()
    core.quit()
