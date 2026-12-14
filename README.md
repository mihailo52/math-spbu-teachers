# Math-Spbu Teachers - Research Topics and Publications

This project displays a catalog of teachers from the Mathematical Department at Saint Petersburg State University (SPbU), showing:

- **Research Topics**: Derived from publication titles using word frequency analysis (excluding stop words and non-math terms)
- **Disciplines Taught**: Real disciplines from the Timetable SPbU API, not just profile tags
- **Supervised Student Works**: Diploma and coursework data
- **Publications**: Full publication records from Pure SPbGU portal

## Features
- 🔍 Search by teacher name, department, disciplines, or research topics
- 📚 View detailed profiles with publications, supervised works, and research direction
- 📊 Visualized as indigo badges for research topics

## How to Use
1. Open the site at https://mihailo52.github.io/math-spbu-teachers/
2. Search for teachers by name, department, or research topics
3. Click "Подробнее" (Details) to see full profile with publications and research direction

## Data Sources
- **Publications**: Pure SPbGU portal (https://pureportal.spbu.ru)
- **Disciplines**: Timetable SPbU API (https://timetable.spbu.ru)
- **Timetable API**: https://timetable.spbu.ru/api/v1/educators/search/{surname}

## Project Structure
- `site/` - Frontend files (HTML, CSS, JavaScript)
- `publications.json` - Full dataset of 338 teachers with publications and research data
- `site/app.js` - Core logic for topic extraction and filtering
- `site/publications.json` - Source dataset (5.2MB, 338 teachers)

## Note
This is a static site that runs locally or via GitHub Pages. The data is pre-processed and does not require server-side processing.