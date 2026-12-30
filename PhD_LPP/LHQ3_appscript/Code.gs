/*
Language History Questionnaire (LHQ3), Traditional Chinese version, as a Google Apps Script web app

Participants open a link, and every finished questionnaire becomes one new row in your Google Sheet.
Questions 23 and 24 of the original LHQ3 are left out, so the last three questions are renumbered:
    Q23, Q24, Q25 here = Q25, Q26, Q27 in the original LHQ3

How to set it up:
    1. Create a new Google Sheet and copy its link into SHEET_LINK_STR below.
    2. Open https://script.google.com, press New project, and replace everything in Code.gs with this file.
    3. Press + > HTML, name the file Index, and replace everything in it with Index.html. Save.
    4. Press Deploy > New deployment > Web app, and choose
           Execute as: Me          Who has access: Anyone
    5. Allow the access Google asks for, then copy the web app link (it ends in /exec).

After changing the code: Deploy > Manage deployments > Edit > Version: New version > Deploy.
This keeps the same link. If you change the questions, also rename or delete the old "LHQ3" tab,
so that a new one with the right column names is made.

Column names in the sheet:
    Q9                      question 9
    Q7_1_聽                 question 7, 1st row of the table, column 聽
    Q13_小學_教學語言       question 13, row 小學, column 教學語言
Ratings are saved as 1-7, ticked boxes as 1. Anything not answered is left empty.
*/

// Paste the link of your Google Sheet between the quotation marks
const SHEET_LINK_STR = "PASTE_YOUR_GOOGLE_SHEET_LINK_HERE";

const SHEET_NAME_STR = "LHQ3";    // the tab that collects the answers; it is made automatically

const FIRST_YEAR_INT = 1970;    // the menu of years goes from the current year back to this one

// ------------------------------------------------------------------ questions

const EDUCATION_LIST = ["博士", "碩士", "學士", "高中", "國中", "小學", "其他"];

// The labels of the 1-7 scales, from 1 to 7
const FREQUENCY_LIST = ["從不", "很少", "偶爾", "有時", "經常", "常常", "總是"];
const ABILITY_LIST = ["很弱", "弱", "有限", "普通", "強", "很強", "極強"];
const AMOUNT_LIST = ["沒有", "很少", "一些", "一般", "很重", "非常重", "極重"];

const FOUR_ROWS_LIST = ["1", "2", "3", "4"];    // tables in which participants fill in the languages themselves

const PARTNER_NOTE_STR = "*如果您未將伴侶包括在家人內，請將其包括在此類別中（例如已婚伴侶）。";
const COLLEAGUE_NOTE_STR = "**同事包括工作環境中的任何人（例如，如果您是老師，請把學生歸為同事）。";

// One dict per question. "type" is one of:
//   text                         words only, no digits
//   number                       digits only (a decimal point is allowed, e.g. 1.5)
//   mixed                        words and digits, e.g. an ID or a test score such as B2
//   long_text                    a big box, words and digits
//   choice                       pick one of "options"
//   scale                        pick 1-7, labelled by "scale"
//   table                        "rows" x "columns"; each column has its own type:
//                                text / number / mixed / scale / check (a box to tick) / year (a menu of years)
// In a table, "row_header" is the title above the row names (only for rows that have names).
const QUESTIONS_LIST = [
    {"id": "Q1", "type": "mixed", "text": "受試者編號", "required": true},
    {"id": "Q2", "type": "number", "text": "年齡"},
    {"id": "Q3", "type": "choice", "text": "性別", "options": ["男", "女", "非二元性別", "不願意透露"]},
    {"id": "Q4", "type": "choice", "text": "教育水準", "options": EDUCATION_LIST},
    {"id": "Q5_父親", "type": "choice", "text": "父母的教育水準：父親", "options": EDUCATION_LIST},
    {"id": "Q5_母親", "type": "choice", "text": "父母的教育水準：母親", "options": EDUCATION_LIST},
    {"id": "Q6", "type": "choice", "text": "慣用手", "options": ["右撇子", "左撇子", "雙撇子"]},

    {"id": "Q7", "type": "table",
     "text": "請依序填寫您的母語及曾經研讀或習得的其他語言，並輸入在聽說讀寫各方面開始使用這些語言的年齡以及使用每種語言的總年數。",
     "notes": ["*注意：對一門語言，您也許學了它然後停止使用它，然後又再次使用它。在這種情況下請寫下您對該語言的累積使用年數。"],
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "聽": "number", "說": "number", "讀": "number", "寫": "number",
                 "累積使用年數*": "number"}},

    {"id": "Q8", "type": "text", "text": "出生地"},
    {"id": "Q9", "type": "text", "text": "現在居住的國家/地區"},

    {"id": "Q10", "type": "table",
     "text": "如果您曾經在現在居住的國家或者出生國之外居住或旅遊超過 3 個月或以上的話，請列出此國家的名稱，逗留的時間，您使用的語言和每種語言使用的頻率。",
     "notes": ["*如果您曾在同一國家旅行多次的話，請把停留總時間加起來。"],
     "scale": FREQUENCY_LIST,
     "rows": FOUR_ROWS_LIST,
     "columns": {"國家/地區": "text", "逗留時間(幾個月)*": "number", "使用語言": "text", "使用頻率": "scale"}},

    {"id": "Q11", "type": "table",
     "text": "請列出您習得其他語言（非母語）的方式。請選擇一個或多個適用的框。",
     "notes": ["*例如 移民到官方語言不是您自己母語的國家或地區，因此透過在該語言環境中的沉浸式學習而掌握此語言。"],
     "rows": FOUR_ROWS_LIST,
     "columns": {"非母語語言": "text", "沉浸*": "check", "課堂學習": "check", "自學": "check"}},

    {"id": "Q12", "type": "table",
     "text": "請列出您在以下情境中開始使用每種所會的語言的年齡（包括母語）。",
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "在家": "number", "和朋友": "number", "在學校": "number", "工作中": "number",
                 "通過語言軟體學習": "number", "通過在線遊戲學習": "number"}},

    {"id": "Q13", "type": "table",
     "text": "請列出每個教育階段您的老師的教學語言。在任何教育階段，如果教學語言出現轉換，請您也列出“轉換後”的語言名稱。如果你曾經歷過任何階段的雙語教學，請選擇“雙語教學”。",
     "row_header": "教育階段",
     "rows": ["小學", "國中", "高中", "學士", "碩士", "博士"],
     "columns": {"教學語言": "text", "(轉換後的語言)": "text", "雙語教學": "check"}},

    {"id": "Q14", "type": "scale",
     "text": "請評價您的語言學習能力。也就是說，與朋友或者其他人相比，您學習新語言的能力如何？",
     "scale": ABILITY_LIST},

    {"id": "Q15", "type": "table",
     "text": "請從聽，說，讀，寫各方面評價您每種所會的語言的能力（包括母語）。",
     "scale": ABILITY_LIST,
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "聽": "scale", "說": "scale", "讀": "scale", "寫": "scale"}},

    {"id": "Q16", "type": "table",
     "text": "請評價使用每種所會的語言時，您的外國人口音有多重。",
     "scale": AMOUNT_LIST,
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "口音": "scale"}},

    {"id": "Q17", "type": "table",
     "text": "如果您曾經參加過任何標準化語言能力測驗（例如：TOEFL, IELTS, TOEIC 等），請列出每種測驗的名稱，所考語言和分數。如果不記得確切的分數，可以列出“粗估得分”。",
     "rows": FOUR_ROWS_LIST,
     "columns": {"考試名稱": "mixed", "考試年份": "year", "所考語言": "text", "分數": "mixed", "粗估得分": "mixed"}},

    {"id": "Q18", "type": "table",
     "text": "請估算您每天在做下列活動時，使用每種所會的語言的時間大約有幾小時（包括母語）。",
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "看電視": "number", "聽廣播": "number", "閱讀(休閒)": "number",
                 "閱讀(學習/工作)": "number", "使用社交媒體和互聯網*": "number", "寫作(學習/工作)": "number"}},

    {"id": "Q19", "type": "table",
     "text": "請估算您每天在和下列人群說話時，使用每種所會的語言的時間大約有幾小時（包括母語）。",
     "notes": [PARTNER_NOTE_STR, COLLEAGUE_NOTE_STR],
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "家人": "number", "朋友*": "number", "同學": "number",
                 "其他 (同事**, 室友等)": "number"}},

    {"id": "Q20", "type": "table",
     "text": "您說話時，是否會混用不同語言的詞或句子？如果您的答案為“是”，請列出您混用的語言並估計在和下列人群正常談話時混用這些語言的頻率。你可以選擇相同的語言作為答案。",
     "notes": [PARTNER_NOTE_STR, COLLEAGUE_NOTE_STR],
     "scale": AMOUNT_LIST,
     "row_header": "",
     "rows": ["家人", "朋友", "同學", "其他 (同事, 室友等)"],
     "columns": {"語言 1": "text", "語言 2": "text", "語言 3": "text", "混用頻率": "scale"}},

    {"id": "Q21", "type": "table",
     "text": "下列情境中，在聽，說，讀，寫各方面，您覺得用什麼語言最容易溝通或者感到最舒服？您可以在以下的問題中選擇部分或者全部相同的語言。",
     "row_header": "",
     "rows": ["在家中", "在學校", "在工作中", "和朋友"],
     "columns": {"聽": "text", "說": "text", "讀": "text", "寫": "text"}},

    {"id": "Q22", "type": "table",
     "text": "您在下列活動中使用每種所會的語言的頻率（包括母語）？",
     "notes": ["*表達情緒包括喊叫，咒駡，表達喜愛等。",
               "**算術包括計數，計算小費等。",
               "***記數字包括記電話號碼，身份證字號等。"],
     "scale": FREQUENCY_LIST,
     "rows": FOUR_ROWS_LIST,
     "columns": {"語言": "text", "思考": "scale", "自言自語": "scale", "表達情緒時*": "scale", "做夢": "scale",
                 "算術**": "scale", "記數字***": "scale", "祈禱": "scale"}},

    // Questions 23 and 24 of the original LHQ3 are left out on purpose

    {"id": "Q23", "type": "long_text",  // new Q23 = old Q25
     "text": "如果您對於上述問題有其他補充回答，可以更好地描述您的語言背景或使用，請寫在下面的評論框裏。"},
    {"id": "Q24", "type": "long_text",  // new Q24 = old Q26
     "text": "如果您還想提供其他與您的語言背景或使用有關的資訊，請寫在下面的評論框裏。"},
    {"id": "Q25", "type": "long_text",  // new Q25 = old Q27
     "text": "您會說/會使用任何方言嗎？請寫出方言的名稱以及您使用該方言的情況。"},
];

// ------------------------------------------------------------------ functions

// Run this once in the editor before deploying: it checks the link and makes the "LHQ3" tab
function testSheet() {
  getAnswerSheet(["Date"].concat(listAnswerNames()));
  console.log("OK! The answers will be saved in: " + SHEET_LINK_STR);
}


// Google runs this function when somebody opens the link: it shows the questionnaire (Index.html)
function doGet() {
  const template = HtmlService.createTemplateFromFile("Index");
  template.questions = QUESTIONS_LIST;
  template.years = [];
  for (let year = new Date().getFullYear(); year >= FIRST_YEAR_INT; year--) {
    template.years.push(year);    // newest year first
  }
  return template.evaluate()
    .setTitle("語言背景問卷 (Language History Questionnaire 3, LHQ3)")
    .addMetaTag("viewport", "width=device-width, initial-scale=1");
}


// Name of one table cell, e.g. Q7_1_聽. Used in the webpage and as the column name in the sheet.
function cellName(questionId, row, column) {
  return questionId + "_" + row + "_" + column.replaceAll("*", "");
}


// Names of all the answers, in the order of the questionnaire
function listAnswerNames() {
  const names = [];
  for (const question of QUESTIONS_LIST) {
    if (question.type === "table") {
      for (const row of question.rows) {
        for (const column in question.columns) {
          names.push(cellName(question.id, row, column));
        }
      }
    } else {
      names.push(question.id);
    }
  }
  return names;
}


// Runs when a participant presses the submit button: adds one row to the sheet
function saveAnswers(answers) {
  const names = listAnswerNames();
  const time = Utilities.formatDate(new Date(), "Asia/Taipei", "yyyy-MM-dd HH:mm:ss");
  const values = [time];
  for (const name of names) {
    let value = String(answers[name] || "").trim();    // "" if not answered
    if (value.startsWith("=")) {
      value = "'" + value;    // so that the sheet does not read it as a formula
    }
    values.push(value);
  }

  // If two participants submit at the same moment, the second one waits for the first
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    const sheet = getAnswerSheet(["Date"].concat(names));
    const lastRow = sheet.getLastRow();
    sheet.insertRowAfter(lastRow);
    // "@" = plain text, so that an ID such as 001 does not become 1
    sheet.getRange(lastRow + 1, 1, 1, values.length).setNumberFormat("@").setValues([values]);
    SpreadsheetApp.flush();    // finish writing before the next participant's turn
  } finally {
    lock.releaseLock();
  }
}


// Return the tab that collects the answers; make it, with the column names, if it is not there yet
function getAnswerSheet(columnNames) {
  const file = SpreadsheetApp.openByUrl(SHEET_LINK_STR);
  let sheet = file.getSheetByName(SHEET_NAME_STR);
  if (sheet === null) {
    sheet = file.insertSheet(SHEET_NAME_STR);
    // a new tab has fewer columns than the questionnaire needs
    sheet.insertColumnsAfter(sheet.getMaxColumns(), columnNames.length - sheet.getMaxColumns());
    sheet.getRange(1, 1, 1, columnNames.length).setValues([columnNames]);
    sheet.setFrozenRows(1);
  }
  return sheet;
}
