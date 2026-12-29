#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Visual LexTALE in three languages (based on LDT.py)

One lexical decision procedure (word / nonword), looped over three languages:
    L1 = Mandarin, L2 = English, L3 = French
The language order is chosen from a menu (1-6) at the start of each session.

Before the first run: fill in "words" and "nonwords" for each language in STIMULI_DICT.

Output, saved in RESULT_DATA_PATH_STR once per session:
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
STIMULI_DICT = {
    "L1": {"language": "Mandarin", "label": "中文", "words": [], "nonwords": []},
    "L2": {"language": "English",  "label": "英文", "words": [], "nonwords": []},
    "L3": {"language": "French",   "label": "法文", "words": [], "nonwords": []},
}

SEQUENCES_DICT = {
    "1": ["L1", "L2", "L3"],
    "2": ["L1", "L3", "L2"],
    "3": ["L2", "L1", "L3"],
    "4": ["L2", "L3", "L1"],
    "5": ["L3", "L1", "L2"],
    "6": ["L3", "L2", "L1"],
}

RESULT_DATA_PATH_STR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "LexTALE_results")

WORD_KEY_STR = "z"
NONWORD_KEY_STR = "slash"
QUIT_KEY_STR = "escape"

FIXATION_SEC_INT = 1
MAX_WAIT_SEC_INT = 5            # response time limit; None = wait until a key is pressed
SHUFFLE_TRIALS_BOOL = True      # False = all words, then all nonwords, in the order listed
FULLSCREEN_BOOL = True

# A font with both Chinese and French characters; change it if characters show up as boxes
FONT_DICT = {"darwin": "PingFang TC", "win32": "Microsoft JhengHei", "linux": "WenQuanYi Zen Hei"}
FONT_STR = FONT_DICT.get(sys.platform, "WenQuanYi Zen Hei")

INSTRUCTIONS_START_STR = """接下來你會看到一連串的字詞，
請依照實驗指示進行按鍵反應。
實驗共有三個部分，每個部分為不同的語言。

當你準備好的時候，請按下空白鍵"""

# One screen per item; {label} becomes the language of the current part
INSTRUCTIONS_LANGUAGE_LIST = [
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

INSTRUCTIONS_END_STR = """實驗結束，謝謝你的參與！

請按空白鍵離開"""


class QuitExperiment(Exception):
    """Raised when Esc is pressed."""


# ------------------------------------------------------------------ set-up

def check_stimuli():
    """Return a list of problems in STIMULI_DICT (empty list = ready to run)."""
    problems_LIST = []
    for code_STR, info_DICT in STIMULI_DICT.items():
        name_STR = "%s (%s)" % (code_STR, info_DICT["language"])
        for kind_STR in ("words", "nonwords"):
            if not info_DICT[kind_STR]:
                problems_LIST.append('%s: "%s" is empty' % (name_STR, kind_STR))
        items_LIST = info_DICT["words"] + info_DICT["nonwords"]
        repeated_LIST = sorted({i_STR for i_STR in items_LIST if items_LIST.count(i_STR) > 1})
        if repeated_LIST:
            problems_LIST.append("%s: listed more than once: %s" % (name_STR, ", ".join(repeated_LIST)))
    return problems_LIST


def ask_session_info():
    """Ask for the subject ID and the language sequence."""
    sub_id_STR = ""
    while not sub_id_STR:
        sub_id_STR = input("Subject: ").strip()

    print("Language sequence:")
    for number_STR, sequence_LIST in SEQUENCES_DICT.items():
        print("  %s: %s  (%s)" % (number_STR, "-".join(sequence_LIST),
                                  " > ".join(STIMULI_DICT[c_STR]["language"] for c_STR in sequence_LIST)))
    choice_STR = ""
    while choice_STR not in SEQUENCES_DICT:
        choice_STR = input("Choose 1-6: ").strip()
    return sub_id_STR, SEQUENCES_DICT[choice_STR]


# ------------------------------------------------------------------ display

def display_ins(win, text_STR):
    """Show an instruction screen until the space bar is pressed."""
    visual.TextStim(win=win, font=FONT_STR, text=text_STR, height=32, wrapWidth=1200).draw()
    win.flip()
    if event.waitKeys(keyList=["space", QUIT_KEY_STR])[0] == QUIT_KEY_STR:
        raise QuitExperiment


def run_trial(win, rt_clock, stim_STR):
    """Fixation, then the stimulus until a response. Return (key, RT in ms), or (None, None) on timeout."""
    visual.TextStim(win=win, font=FONT_STR, text="+", height=48).draw()
    win.flip()
    core.wait(FIXATION_SEC_INT)

    visual.TextStim(win=win, font=FONT_STR, text=stim_STR, height=48, wrapWidth=1200).draw()
    # Both run at the moment the stimulus appears: drop early key presses, start timing
    win.callOnFlip(event.clearEvents)
    win.callOnFlip(rt_clock.reset)
    win.flip()

    keys_LIST = event.waitKeys(maxWait=MAX_WAIT_SEC_INT if MAX_WAIT_SEC_INT is not None else float("inf"),
                               keyList=[WORD_KEY_STR, NONWORD_KEY_STR, QUIT_KEY_STR],
                               timeStamped=rt_clock, clearEvents=False)
    if not keys_LIST:
        return None, None
    key_STR, rt_FLOAT = keys_LIST[0]
    if key_STR == QUIT_KEY_STR:
        raise QuitExperiment
    return key_STR, round(rt_FLOAT * 1000, 1)


def run_language(win, rt_clock, code_STR, part_INT, session_DICT, results_LIST):
    """Run the lexical decision task for one language, appending one dict per trial to results_LIST."""
    info_DICT = STIMULI_DICT[code_STR]
    for text_STR in INSTRUCTIONS_LANGUAGE_LIST:
        display_ins(win, text_STR.format(part=part_INT, label=info_DICT["label"]))

    trials_LIST = ([(s_STR, "word") for s_STR in info_DICT["words"]]
                   + [(s_STR, "nonword") for s_STR in info_DICT["nonwords"]])
    if SHUFFLE_TRIALS_BOOL:
        random.shuffle(trials_LIST)

    for trial_no_INT, (stim_STR, stim_type_STR) in enumerate(trials_LIST, start=1):
        key_STR, rt_FLOAT = run_trial(win, rt_clock, stim_STR)
        response_STR = {WORD_KEY_STR: "word", NONWORD_KEY_STR: "nonword"}.get(key_STR, "no_response")
        results_LIST.append({**session_DICT,
                             "Part": part_INT,
                             "Language_code": code_STR,
                             "Language": info_DICT["language"],
                             "Trial": trial_no_INT,
                             "Stimuli": stim_STR,
                             "Stim_type": stim_type_STR,
                             "Keypress": key_STR,
                             "Response": response_STR,
                             "RT_ms": rt_FLOAT,
                             "ACC": int(response_STR == stim_type_STR)})


# ------------------------------------------------------------------ results

def summarise(trials_DF):
    """
    ACC (%) and mean RT (ms) for each language, plus an overall row.
    A timeout counts as an error in ACC and is left out of every RT mean.
    LexTALE_score = mean of the word ACC and the nonword ACC.
    """
    def one_row(data_DF, code_STR, language_STR):
        words_DF = data_DF[data_DF["Stim_type"] == "word"]
        nonwords_DF = data_DF[data_DF["Stim_type"] == "nonword"]

        def correct_rt(d_DF):
            return d_DF.loc[d_DF["ACC"] == 1, "RT_ms"].mean()

        return {"Sub_id": data_DF["Sub_id"].iloc[0],
                "Date": data_DF["Date"].iloc[0],
                "Sequence": data_DF["Sequence"].iloc[0],
                "Language_code": code_STR,
                "Language": language_STR,
                "N_words": len(words_DF),
                "N_nonwords": len(nonwords_DF),
                "N_words_correct": words_DF["ACC"].sum(),
                "N_nonwords_correct": nonwords_DF["ACC"].sum(),
                "N_no_response": (data_DF["Response"] == "no_response").sum(),
                "ACC_all": data_DF["ACC"].mean() * 100,
                "ACC_words": words_DF["ACC"].mean() * 100,
                "ACC_nonwords": nonwords_DF["ACC"].mean() * 100,
                "LexTALE_score": (words_DF["ACC"].mean() + nonwords_DF["ACC"].mean()) / 2 * 100,
                "RT_all": data_DF["RT_ms"].mean(),
                "RT_correct": correct_rt(data_DF),
                "RT_correct_words": correct_rt(words_DF),
                "RT_correct_nonwords": correct_rt(nonwords_DF)}

    trials_DF = trials_DF.assign(RT_ms=pd.to_numeric(trials_DF["RT_ms"]))
    rows_LIST = [one_row(data_DF, code_STR, data_DF["Language"].iloc[0])
                 for code_STR, data_DF in trials_DF.groupby("Language_code", sort=False)]
    overall_DICT = one_row(trials_DF, "ALL", "ALL")
    overall_DICT["LexTALE_score"] = None    # only meaningful within one language
    return pd.DataFrame(rows_LIST + [overall_DICT]).round(2)


def save_results(results_LIST, sub_id_STR, time_stamp_STR):
    if not results_LIST:
        print("No trials were run, nothing saved.")
        return
    base_STR = os.path.join(RESULT_DATA_PATH_STR, "%s_%s_LexTALE_" % (sub_id_STR, time_stamp_STR))
    trials_DF = pd.DataFrame(results_LIST)
    # utf-8-sig so that Excel shows Chinese and French characters correctly
    trials_DF.to_csv(base_STR + "trials.csv", index=False, encoding="utf-8-sig")
    print("Saved:", base_STR + "trials.csv")

    summary_DF = summarise(trials_DF)
    summary_DF.to_csv(base_STR + "summary.csv", index=False, encoding="utf-8-sig")
    print("Saved:", base_STR + "summary.csv")
    print(summary_DF[["Language", "ACC_all", "LexTALE_score", "RT_correct"]].to_string(index=False))


# ------------------------------------------------------------------ main

if __name__ == "__main__":

    # Step_1: check that the word lists are filled in; stop here if not
    problems_LIST = check_stimuli()
    if problems_LIST:
        print("Please fix the word lists in STIMULI_DICT first:")
        for p_STR in problems_LIST:
            print("  -", p_STR)
        core.quit()

    # Step_2: key in the subject ID and choose the language sequence (1-6)
    sub_id_STR, sequence_LIST = ask_session_info()

    # Step_3: prepare the session info, the result folder and the list that collects every trial
    now_DATETIME = datetime.now()
    session_DICT = {"Sub_id": sub_id_STR,
                    "Date": now_DATETIME.strftime("%Y-%m-%d"),
                    "Sequence": "-".join(sequence_LIST)}
    os.makedirs(RESULT_DATA_PATH_STR, exist_ok=True)
    results_LIST = []

    # Step_4: open the experiment window
    win = visual.Window(color=[-1, -1, -1], units="pix", fullscr=FULLSCREEN_BOOL)

    try:
        win.mouseVisible = False
        rt_clock = core.Clock()

        # Step_5: show the opening instructions
        display_ins(win, INSTRUCTIONS_START_STR)

        # Step_6: run the same LDT procedure three times, once per language
        for part_INT, code_STR in enumerate(sequence_LIST, start=1):
            run_language(win, rt_clock, code_STR, part_INT, session_DICT, results_LIST)

        # Step_7: show the ending screen
        display_ins(win, INSTRUCTIONS_END_STR)

    except QuitExperiment:
        print("Stopped early with Esc.")

    finally:
        # Step_8: close the window, then calculate and save all the RT & ACC
        # (also reached after Esc or an error, so finished trials are never lost)
        win.close()
        save_results(results_LIST, sub_id_STR, now_DATETIME.strftime("%Y%m%d-%H%M%S"))

    # Step_9: close everything still running in the background
    core.quit()
