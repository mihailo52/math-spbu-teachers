# SPbU MatMech Faculty Web Application

## Overview
This project provides a web application for displaying faculty members from the Department of Mathematics and Mechanics (MatMech) at St. Petersburg State University (SPbU). The application includes:
- Faculty publications
- Research topics
- Supervised works
- Disciplines taught

## Features
- Dynamic filtering by department
- Search functionality
- Responsive design using Tailwind CSS
- JSON data management for faculty information

## Setup Instructions

### Prerequisites
- Node.js installed
- GitHub Pages account for deployment

### Local Development
1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd site
   ```

2. Open `index.html` in a browser to view the application.

### Deployment to GitHub Pages
1. Push your changes to the `main` branch.
2. Go to your GitHub repository settings.
3. Navigate to the "Pages" section and enable GitHub Pages.
4. Select the `main` branch as the source.
5. Wait for the deployment to complete (usually a few minutes).

## Data Structure
The `publications.json` file contains structured data about faculty members, including:
- Name
- Department
- Publications
- Research topics
- Supervised works
- Disciplines

## How to Update Data
1. Update the `publications.json` file with the latest data.
2. Commit and push the changes to the `main` branch.
3. Refresh the browser to see the updated data.

## Known Issues
- Ensure browser cache is cleared (Ctrl+F5) after updating data to see changes.
- GitHub Pages may take a few minutes to update after pushing changes.

## Contact
For any questions or issues, please contact:
- [Your Name]
- [Your Email]

## License
This project is open-source and available under the MIT License.

## Обновление данных парсером

Парсер проверяет всех преподавателей из `publications.json`; существующие непустые списки публикаций не пропускаются.

Установить зависимости:

```bash
python -m pip install requests beautifulsoup4 lxml urllib3
```

Запустить из папки `site` (или из корня, где лежат файлы):

```bash
python proj1.py
```

Дополнительные режимы:

```bash
python proj1.py --skip-pure       # только ВКР
python proj1.py --skip-diploma    # только Pure Portal
python proj1.py --dry-run         # проверка без записи JSON и отчёта
```

После успешного запуска обновляются `publications.json`, `parser.log` и `report.md`.
Для Pure Portal профиль принимается только при точном совпадении полного ФИО.
Для ВКР учитываются только строки с точным совпадением ФИО в колонке
«Научный руководитель». Сортировка ВКР — по году по убыванию.

Если сайт недоступен или его HTML изменился, парсер записывает ошибку в `parser.log`.
При такой ошибке прежние публикации/ВКР не заменяются фиктивными пустыми данными.
