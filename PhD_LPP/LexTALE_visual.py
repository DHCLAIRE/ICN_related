#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Visual LexTALE in three languages (based on LDT.py)

One lexical decision procedure (word / nonword), looped over three languages:
    L1 = Mandarin, L2 = English, L3 = French
The language order is chosen from a menu (1-6) at the start of each session.

Before the first run: fill in one word list per language, the csv files in STIM_DATA_PATH_STR.
Each file has 3 columns (upper or lower case does not matter):
    Index       position of the item; items are always shown in this order, never shuffled
                0 = practice item: shown first and saved, but not counted in ACC, RT or the score
    word        the item to display
    word_type   1 = real word, 0 = pseudoword

Output, saved in RESULT_DATA_PATH_STR once per session:
    <sub_id>_<time>_LexTALE_trials.csv    one row per trial, all three languages
    <sub_id>_<time>_LexTALE_summary.csv   ACC, RT and LexTALE score per language + overall

Press Esc on any screen that waits for a key to stop early; finished trials are still saved.
"""

import os
import sys
from datetime import datetime

import pandas as pd
from psychopy import visual, core, event

# ------------------------------------------------------------------ settings

# "file" is the word list (columns: Index, word, word_type) inside STIM_DATA_PATH_STR
STIMULI_DICT = {
    "L1": {"language": "Mandarin", "label": "中文", "file": "LexTALE_L1_Mandarin.csv"},
    "L2": {"language": "English",  "label": "英文", "file": "LexTale_ENG_stim.csv"},
    "L3": {"language": "French",   "label": "法文", "file": "LexTALE_L3_French.csv"},
}

SEQUENCES_DICT = {
    "1": ["L1", "L2", "L3"],
    "2": ["L1", "L3", "L2"],
    "3": ["L2", "L1", "L3"],
    "4": ["L2", "L3", "L1"],
    "5": ["L3", "L1", "L2"],
    "6": ["L3", "L2", "L1"],
}

SCRIPT_PATH_STR = os.path.dirname(os.path.abspath(__file__))
STIM_DATA_PATH_STR = os.path.join(SCRIPT_PATH_STR, "LexTALE_stimuli")
RESULT_DATA_PATH_STR = os.path.join(SCRIPT_PATH_STR, "LexTALE_results")

WORD_KEY_STR = "z"
NONWORD_KEY_STR = "slash"
QUIT_KEY_STR = "escape"

# What each key means, in the same coding as word_type: 1 = real word, 0 = pseudoword
RESPONSE_DICT = {WORD_KEY_STR: 1, NONWORD_KEY_STR: 0}

FIXATION_SEC_INT = 1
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

def load_word_list(file_STR):
    """
    Read one word list csv.
    Return (items, problems): items = [(Index, word, word_type), ...] in Index order
    (practice items, Index 0, first and in the order of the file),
    problems = list of messages (empty list = ready to run).
    """
    path_STR = os.path.join(STIM_DATA_PATH_STR, file_STR)
    try:
        # Everything is read as text, so that words such as "null" or "nan" stay words
        words_DF = pd.read_csv(path_STR, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except FileNotFoundError:
        return [], ["file not found: " + path_STR]
    except UnicodeDecodeError:
        return [], ['not saved as UTF-8 (in Excel, save as "CSV UTF-8")']
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return [], ["empty, or not a comma-separated csv file"]

    words_DF.columns = words_DF.columns.str.strip().str.lower()
    missing_LIST = [c_STR for c_STR in ("index", "word", "word_type") if c_STR not in words_DF.columns]
    if missing_LIST:
        return [], ["missing column: " + ", ".join(missing_LIST)]

    items_LIST = []
    problems_LIST = []
    for row_INT, row_TUPLE in enumerate(zip(words_DF["index"], words_DF["word"], words_DF["word_type"]), start=2):
        index_STR, word_STR, type_STR = [str(v_STR).strip() for v_STR in row_TUPLE]
        if not (index_STR or word_STR or type_STR):
            continue    # empty row, often left at the end by Excel
        if not index_STR.isdecimal():
            problems_LIST.append('row %d: Index "%s" is not a whole number' % (row_INT, index_STR))
        elif not word_STR:
            problems_LIST.append("row %d: word is empty" % row_INT)
        elif type_STR not in ("0", "1"):
            problems_LIST.append('row %d: word_type "%s" is not 1 or 0' % (row_INT, type_STR))
        else:
            items_LIST.append((int(index_STR), word_STR, int(type_STR)))

    for column_INT, column_STR in enumerate(("Index", "word")):
        values_LIST = [str(item_TUPLE[column_INT]) for item_TUPLE in items_LIST]
        if column_STR == "Index":
            values_LIST = [v_STR for v_STR in values_LIST if v_STR != "0"]    # practice items share Index 0
        repeated_LIST = sorted({v_STR for v_STR in values_LIST if values_LIST.count(v_STR) > 1})
        if repeated_LIST:
            problems_LIST.append("%s listed more than once: %s" % (column_STR, ", ".join(repeated_LIST)))
    if not problems_LIST and {item_TUPLE[2] for item_TUPLE in items_LIST if item_TUPLE[0] > 0} != {0, 1}:
        problems_LIST.append("needs both real words (1) and pseudowords (0)" if items_LIST
                             else "no words filled in yet")
    return sorted(items_LIST, key=lambda item_TUPLE: item_TUPLE[0]), problems_LIST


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
    """
    Fixation, then the stimulus, which stays until a response key is pressed (no time limit).
    Return (key, RT in ms).
    """
    visual.TextStim(win=win, font=FONT_STR, text="+", height=48).draw()
    win.flip()
    core.wait(FIXATION_SEC_INT)

    visual.TextStim(win=win, font=FONT_STR, text=stim_STR, height=48, wrapWidth=1200).draw()
    # Both run at the moment the stimulus appears: drop early key presses, start timing
    win.callOnFlip(event.clearEvents)
    win.callOnFlip(rt_clock.reset)
    win.flip()

    keys_LIST = event.waitKeys(keyList=[WORD_KEY_STR, NONWORD_KEY_STR, QUIT_KEY_STR],
                               timeStamped=rt_clock, clearEvents=False)
    key_STR, rt_FLOAT = keys_LIST[0]
    if key_STR == QUIT_KEY_STR:
        raise QuitExperiment
    return key_STR, round(rt_FLOAT * 1000, 1)


def run_language(win, rt_clock, code_STR, items_LIST, part_INT, session_DICT, results_LIST):
    """
    Run the lexical decision task for one language, in the fixed order of its word list.
    One dict per trial is appended to results_LIST.
    ACC = 1 if the response matches the word_type given in the word list, otherwise 0.
    """
    info_DICT = STIMULI_DICT[code_STR]
    for text_STR in INSTRUCTIONS_LANGUAGE_LIST:
        display_ins(win, text_STR.format(part=part_INT, label=info_DICT["label"]))

    for trial_no_INT, (index_INT, stim_STR, word_type_INT) in enumerate(items_LIST, start=1):
        key_STR, rt_FLOAT = run_trial(win, rt_clock, stim_STR)
        response_INT = RESPONSE_DICT[key_STR]    # 1 = real word, 0 = pseudoword
        results_LIST.append({**session_DICT,
                             "Part": part_INT,
                             "Language_code": code_STR,
                             "Language": info_DICT["language"],
                             "Trial": trial_no_INT,
                             "Index": index_INT,
                             "Stimuli": stim_STR,
                             "Word_type": word_type_INT,
                             "Keypress": key_STR,
                             "Response": response_INT,
                             "RT_ms": rt_FLOAT,
                             "ACC": int(response_INT == word_type_INT)})


# ------------------------------------------------------------------ results

def summarise(trials_DF):
    """
    ACC (%) and mean RT (ms) for each language, plus an overall row.
    Practice items (Index 0) must be left out before calling this.
    LexTALE_score = mean of the word ACC and the nonword ACC.
    """
    def one_row(data_DF, code_STR, language_STR):
        words_DF = data_DF[data_DF["Word_type"] == 1]
        nonwords_DF = data_DF[data_DF["Word_type"] == 0]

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
                "ACC_all": data_DF["ACC"].mean() * 100,
                "ACC_words": words_DF["ACC"].mean() * 100,
                "ACC_nonwords": nonwords_DF["ACC"].mean() * 100,
                "LexTALE_score": (words_DF["ACC"].mean() + nonwords_DF["ACC"].mean()) / 2 * 100,
                "RT_all": data_DF["RT_ms"].mean(),
                "RT_correct": correct_rt(data_DF),
                "RT_correct_words": correct_rt(words_DF),
                "RT_correct_nonwords": correct_rt(nonwords_DF)}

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

    scored_DF = trials_DF[trials_DF["Index"] > 0]    # leave out the practice items
    if scored_DF.empty:
        print("Only practice items were run, no summary saved.")
        return
    summary_DF = summarise(scored_DF)
    summary_DF.to_csv(base_STR + "summary.csv", index=False, encoding="utf-8-sig")
    print("Saved:", base_STR + "summary.csv")
    print(summary_DF[["Language", "ACC_all", "LexTALE_score", "RT_correct"]].to_string(index=False))


# ------------------------------------------------------------------ main

if __name__ == "__main__":

    # Step_1: load the three word lists; stop here if any of them has a problem
    word_lists_DICT = {}
    ready_BOOL = True
    for code_STR, info_DICT in STIMULI_DICT.items():
        word_lists_DICT[code_STR], problems_LIST = load_word_list(info_DICT["file"])
        for problem_STR in problems_LIST:
            print("Please fix %s: %s" % (info_DICT["file"], problem_STR))
            ready_BOOL = False
    if not ready_BOOL:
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
            run_language(win, rt_clock, code_STR, word_lists_DICT[code_STR], part_INT, session_DICT, results_LIST)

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
