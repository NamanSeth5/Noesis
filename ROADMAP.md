# Exam Study Planner: Step-by-Step Build Roadmap

Every step below is written so it can be copied on its own as a prompt. Mention which step number you are on and what you have already built, and ask for help with that step only. Finish each phase before moving to the next one.

## Phase 0: Setup and Python basics

**Step 1.** Install Python on my laptop and check that it works by running a program that prints a message.

**Step 2.** Install VS Code, add the Python extension, and run my first Python file from inside it.

**Step 3.** Create a free GitHub account, install Git, and create an empty repository called study-planner with a README file.

**Step 4.** Teach me Python basics in small lessons with exercises: variables, input and output, lists, dictionaries, if statements, loops and functions.

**Step 5.** Teach me how Python handles dates and times using the datetime module, with small practice exercises.

**Step 6.** Show me how to organise the project into a folder with separate files (for example main.py, planner.py, storage.py) and how to create a virtual environment and a requirements.txt file.

## Phase 1: Core planner in the terminal

**Step 7.** Write a Python program that asks for subject name, exam date, exam start time, difficulty from 1 to 5, and the hours I can study per day, and stores them in a list of dictionaries. Explain every line.

**Step 8.** Add input validation so the program does not crash on a wrong date format, a negative number, or an exam date in the past.

**Step 9.** Allow adding several subjects in a loop, and let me view, edit and delete a subject.

**Step 10.** Calculate the number of days left for each exam and print a simple plan such as 'Today: Signals 2h, Microprocessors 1h'.

**Step 11.** Move the planner logic into functions in a separate file and write a few simple tests to check that the day-count calculation is correct.

## Phase 2: Real-time countdown and smarter scheduling

**Step 12.** Use the current date and time, with the Asia/Kolkata timezone set explicitly, to calculate exactly how many hours are left before each exam. Explain why a hosted app would show the wrong time without the timezone setting.

**Step 13.** Subtract sleep hours, meal and break time, and a buffer before the exam from the hours left, to get my real available study hours for each exam.

**Step 14.** Create a priority score for each subject based on difficulty and days left, and split my daily study hours across subjects in proportion to that score.

**Step 15.** Estimate the hours each subject needs from its difficulty (and later from its topics), then compute a feasibility score that compares hours needed against hours available.

**Step 16.** Add a feature to mark each day's task as done or missed, and when a session is missed, spread the missed hours over the remaining days.

**Step 17.** Handle edge cases: an exam tomorrow, two exams on the same day, a subject with zero days left, and more required hours than available hours.

**Step 18.** Add a triage mode that triggers when the feasibility score is too low, so the app drops low-priority work and keeps only the most important parts of the syllabus.

## Phase 3: Tone modes

**Step 19.** Design a list of tone options such as professional, casual, strict coach, hype man, and roast me, and decide where the tone setting is stored.

**Step 20.** Write a function that takes the plan numbers (hours left, hours needed, feasibility score, today's tasks) and returns the same message in the chosen tone using templates, without any AI yet.

**Step 21.** Create special messages for situations such as only one day between exams, a very low feasibility score, a missed day, and a plan that is on track, so the tone is always honest about the real situation.

**Step 22.** Replace the templates with a call to an AI API (Gemini free tier or Claude), where the plan stays calculated by my code and the AI only rewrites the wording in the selected tone. Show how to keep the API key secret.

## Phase 4: Saving data and building the web interface

**Step 23.** Save subjects, settings and progress to a JSON file or a SQLite database so nothing is lost when the app closes, and explain which one suits my project better.

**Step 24.** Install Streamlit and convert my terminal program into a simple web page with a form to add subjects and a button to generate the plan.

**Step 25.** Build a sidebar for settings: study hours per day, sleep hours, buffer time and tone.

**Step 26.** Display the plan as a clean table and add a countdown for each exam that shows days and hours left.

**Step 27.** Add a progress chart (Plotly or Matplotlib) showing the percentage completed for each subject.

**Step 28.** Make the Streamlit layout work well on a phone screen and test it on both phone and laptop.

**Step 29.** Add session handling so that the app remembers the user's data between page refreshes.

## Phase 5: First deployment and version 1 release

**Step 30.** Write a clear README with the problem statement, features, screenshots, setup steps and a short demo GIF.

**Step 31.** Push the project to GitHub with a proper .gitignore so that API keys and personal data are not uploaded.

**Step 32.** Deploy the app for free on Streamlit Community Cloud, set the API key as a secret, and get a public link.

**Step 33.** Test the live app on a phone and a laptop, fix any layout or timezone bugs, and tag this as version 1.

## Phase 6: Upload pipeline for papers and study material

**Step 34.** Add a file upload field to the Streamlit app for previous year question papers, and a separate one for study material.

**Step 35.** Write a function that extracts text from text-based PDF files and shows the text on screen for checking.

**Step 36.** Add support for Word (.docx) files and extract their text, including text inside tables.

**Step 37.** Add support for PowerPoint (.pptx) files and extract text slide by slide, keeping the slide numbers.

**Step 38.** Add support for images and scanned PDFs, either by using OCR (Tesseract) or by sending the image to an AI model that can read it, and compare the accuracy of both.

**Step 39.** Keep track of page or slide numbers for every piece of extracted text, so that topics can later be linked to exact pages.

**Step 40.** Handle bad files: too large, password-protected, empty, or unreadable, with friendly error messages.

**Step 41.** Clean the extracted text by removing headers, footers, page numbers and repeated lines.

## Phase 7: Analysing previous year questions

**Step 42.** Split the extracted paper text into individual questions, keeping the question number, marks, year and any sub-parts. Start with one paper format and then generalise.

**Step 43.** Send each question to an AI API with a clear prompt and get a structured JSON answer containing the category, the marks and the topic.

**Step 44.** Define the categories I want: theory, derivation, numerical, diagram-based, short note, and compare or differentiate, and write the prompt so that the AI picks exactly one.

**Step 45.** Show the results in an editable table so that I can correct wrong categories or topics before they are saved.

**Step 46.** Count how often each category appears per year and per subject, and show the pattern in a chart.

**Step 47.** Build a repeated-question detector that flags questions that appeared the same or nearly the same across different years.

**Step 48.** Manually label about 50 questions myself, compare them with the app's labels, calculate the accuracy, and improve the prompt based on the mistakes.

## Phase 8: Topic extraction, difficulty and exam relevance

**Step 49.** Extract a list of topics and subtopics from the study material or syllabus, linked to the page or slide numbers where each topic appears.

**Step 50.** Match each past question to a topic so that every topic has a list of the questions asked from it.

**Step 51.** Calculate an exam relevance score for each topic from how many years it appeared, the marks it carried, and how recent the appearances were.

**Step 52.** Calculate a difficulty score by combining the AI's estimate, the marks and question types for the topic, and my own rating.

**Step 53.** Let me edit topics, merge duplicates, and override difficulty and relevance values.

**Step 54.** Show a topic table sorted by relevance with columns for difficulty, past questions, and pages in the study material.

## Phase 9: Smart step-by-step daily plan

**Step 55.** Replace subject-level planning with topic-level planning, so that the schedule assigns topics to days based on relevance, difficulty and time available.

**Step 56.** For each day, generate concrete action steps such as 'read pages 12 to 30, solve these past questions, write down the formulas', without explaining the content itself.

**Step 57.** Let me enter the number of days I want to spend, and divide the syllabus into parts that fit those days.

**Step 58.** Add a confidence rating from 1 to 5 after studying a topic, and make weak topics come back on later days for revision.

**Step 59.** Make the rescheduling work at topic level, so that missed topics move to later days and low-priority topics are dropped first when time is short.

**Step 60.** Balance the time across several exams that fall close together, so that no subject is ignored.

**Step 61.** Connect the tone setting to the new plan so the daily message stays accurate and fits the chosen tone.

## Phase 10: Last-minute revision mode

**Step 62.** Add a revision mode where I enter the hours I have left, and the app ranks the topics by relevance multiplied by marks.

**Step 63.** Fit as many top-ranked topics as possible into the hours entered, and show what is included and what is skipped.

**Step 64.** For each included topic show the past questions to look at and the pages to skim, and show a short checklist.

**Step 65.** Add a quick-revision page that collects formulas and key derivations found in the study material.

## Phase 11: Extra features

**Step 66.** Add a mock test generator that builds a timed paper from past questions with a realistic mix of question types and marks.

**Step 67.** Add study resource suggestions by using the real YouTube Data API to search each topic name, so that video links are always real and never made up by the AI.

**Step 68.** Show those video links next to each topic along with the matching pages in the user's own material.

**Step 69.** Export the plan as a PDF file.

**Step 70.** Export the plan to Google Calendar or as an .ics calendar file.

**Step 71.** Add reminders through email or a Telegram bot for the day's plan.

**Step 72.** Add user accounts or a simple login so that more than one person can have saved plans.

**Step 73.** Make the app installable on a phone home screen as a PWA, or wrap it in a simple web framework if Streamlit becomes limiting.

## Phase 12: Quality, safety and cost

**Step 74.** Add error handling for AI failures such as timeouts, rate limits and badly formatted answers, with retries and fallbacks.

**Step 75.** Add caching so that the same file is not sent to the AI repeatedly, to save cost and time.

**Step 76.** Check API usage limits and add a usage counter to stay inside the free tier.

**Step 77.** Write a privacy note in the README that explains what is stored and what is deleted.

**Step 78.** Test the app on at least five different real papers and study materials from my own subjects and record what fails.

**Step 79.** Fix the top issues found in testing and record the before and after results.

## Phase 13: Resume and interview preparation

**Step 80.** Record a two-minute demo video and add the live link, GitHub link and screenshots to the README.

**Step 81.** Write three resume bullet points for the project, each with a number such as classification accuracy, number of papers analysed, or hours saved.

**Step 82.** List the technical decisions I made (timezone handling, using AI for wording but code for calculations, real YouTube search instead of AI links) and prepare a short explanation for each for interviews.

**Step 83.** Prepare answers to likely interview questions: why I built it, what was the hardest bug, how I measured accuracy, what I would improve next.

**Step 84.** Write a short project description for LinkedIn and for my portfolio.

## V1.0

**Intelligent Study Planner**

Core functioning product

- Exam countdowns
- Intelligent subject scheduling
- Feasibility score and triage mode
- Progress tracking and rescheduling
- Persistent storage
- Web interface and deployment

## V2.0

**AI-Powered Exam Analysis**

The main differentiator of Noesis

- Study material and PYQ uploads
- Question classification
- Repeated question detection
- Topic relevance and difficulty scores
- Source-linked recommendations

## V3.0

**Adaptive Study Assistant**

- Topic-level scheduling
- Personalised revision
- Preparation and confidence tracking
- Last-minute revision mode
- Mock test generation

## V4.0

**Complete Study Platform**

- User accounts
- Productivity analytics
- Calendar integration
- Notifications
- Installable mobile experience
