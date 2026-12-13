let teachersData = [];

// Стоп-слова для анализа названий публикаций
const STOP_WORDS = new Set([
    "и", "в", "на", "по", "для", "от", "до", "из", "к", "у", "о", "а", "но", "или", "ни", "не", "что", "как", "так", "это", "то", "же", "ли", "бы", "быть", "был", "была", "было", "были", "есть", "нет", "да", "уже", "еще", "ещё", "только", "также", "такой", "такая", "такое", "такие", "этот", "эта", "эти", "тот", "та", "те", "свой", "свои", "своя", "своё", "его", "её", "их", "мы", "вы", "он", "она", "они", "при", "без", "над", "под", "за", "через", "между", "перед", "после", "около", "против", "среди", "вместе", "внутри", "во", "об", "со", "с",
    "the", "of", "and", "to", "in", "for", "on", "with", "at", "by", "from", "as", "an", "a", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "can", "shall", "must", "not", "or", "but", "if", "then", "than", "that", "this", "these", "those", "it", "its", "he", "she", "they", "we", "you", "i", "me", "him", "her", "us", "them", "my", "your", "his", "her", "its", "our", "their", "some", "any", "all", "each", "every", "both", "few", "more", "most", "other", "such", "no", "nor", "only", "own", "same", "so", "too", "very", "just", "about", "above", "after", "again", "against", "before", "between", "during", "through", "under", "until", "while", "where", "when", "why", "how", "what", "which", "who", "whom", "whose"
]);

// Извлекаем направление научной деятельности из ВСЕХ названий публикаций
// Используем биграммы и триграммы, чтобы получать осмысленные фразы
// (например "теория галуа", "дифференциальные уравнения"), а не отдельные слова
function extractTopics(publications) {
    if (!publications || publications.length === 0) return [];
    const phraseFreq = {};

    publications.forEach(pub => {
        const title = (pub.title || "").toLowerCase();
        // Разбиваем на слова (кириллица и латиница, от 3 символов)
        const words = title.match(/[а-яёa-z]{3,}/g) || [];
        // Оставляем только значимые слова
        const meaningful = words.filter(w => !STOP_WORDS.has(w));

        // Одиночные значимые слова (вес 1)
        meaningful.forEach(w => {
            phraseFreq[w] = (phraseFreq[w] || 0) + 1;
        });

        // Биграммы — двухсловные фразы (вес 2, т.к. более информативны)
        for (let i = 0; i < meaningful.length - 1; i++) {
            const bigram = meaningful[i] + " " + meaningful[i + 1];
            phraseFreq[bigram] = (phraseFreq[bigram] || 0) + 2;
        }

        // Триграммы — трёхсловные фразы (вес 3)
        for (let i = 0; i < meaningful.length - 2; i++) {
            const trigram = meaningful[i] + " " + meaningful[i + 1] + " " + meaningful[i + 2];
            phraseFreq[trigram] = (phraseFreq[trigram] || 0) + 3;
        }
    });

    // Сортируем по частоте (с учётом весов)
    const sorted = Object.entries(phraseFreq)
        .sort((a, b) => b[1] - a[1]);

    // Отбираем топ, убирая дубли: если фраза является подстрокой
    // уже выбранной более длинной фразы — пропускаем
    const result = [];
    const chosen = new Set();
    for (const [phrase, freq] of sorted) {
        // Пропускаем фразу, если она содержится в уже выбранной
        const isSubsumed = result.some(r => r.includes(phrase) && r !== phrase);
        if (isSubsumed) continue;
        // Пропускаем одиночное слово, если оно входит в уже выбранную фразу
        const wordSubsumed = phrase.split(" ").length === 1 && result.some(r => r.split(" ").includes(phrase));
        if (wordSubsumed) continue;
        // Минимальная частота: хотя бы 2 упоминания (или 1 для малого числа публикаций)
        if (freq < 2 && result.length > 0) {
            // Допускаем одиночные редкие слова только если мало публикаций
            if (phrase.split(" ").length === 1) continue;
        }
        result.push(phrase);
        chosen.add(phrase);
        if (result.length >= 8) break;
    }

    // Если ничего не нашлось (мало публикаций) — берём просто топ-5 слов
    if (result.length === 0) {
        return sorted.slice(0, 5).map(e => e[0]);
    }

    return result;
}

document.addEventListener("DOMContentLoaded", async () => {
    try {
        const response = await fetch("publications.json");
        teachersData = await response.json();
        renderTeachers(teachersData);
        document.getElementById("counter").textContent = teachersData.length;
    } catch (error) {
        console.error("Ошибка загрузки данных:", error);
        document.getElementById("teachersGrid").innerHTML =
            `<p class="col-span-3 text-red-500 text-center">Ошибка загрузки файла publications.json. Убедитесь, что запуск идет через локальный сервер.</p>`;
    }

    document.getElementById("searchInput").addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().trim();
        const filtered = teachersData.filter(t => {
            const fio = (t.fio || "").toLowerCase();
            const dept = (t.department || "").toLowerCase();
            const disciplines = (t.disciplines || []).join(" ").toLowerCase();
            const topics = extractTopics(t.publications).join(" ").toLowerCase();
            return fio.includes(query) || dept.includes(query) || disciplines.includes(query) || topics.includes(query);
        });
        renderTeachers(filtered);
        document.getElementById("counter").textContent = filtered.length;
    });
});

function renderTeachers(list) {
    const grid = document.getElementById("teachersGrid");
    const noResults = document.getElementById("noResults");
    grid.innerHTML = "";

    if (list.length === 0) {
        noResults.classList.remove("hidden");
        return;
    } else {
        noResults.classList.add("hidden");
    }

    list.forEach((t) => {
        const card = document.createElement("div");
        card.className = "bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition flex flex-col justify-between";

        const topics = extractTopics(t.publications);
        const topicsHtml = topics.length > 0
            ? topics.map(tag => `<span class="bg-indigo-50 text-indigo-700 text-xs px-2.5 py-1 rounded-full">${tag}</span>`).join("")
            : '<span class="text-gray-400 text-xs">Темы не определены</span>';

        const disciplinesHtml = (t.disciplines && t.disciplines.length > 0)
            ? `<p class="text-sm text-gray-600 mt-2"><strong>Дисциплины:</strong> ${t.disciplines.slice(0, 3).join(", ")}${t.disciplines.length > 3 ? '...' : ''}</p>`
            : '';

        card.innerHTML = `
            <div>
                <h3 class="font-bold text-lg text-blue-900">${t.fio}</h3>
                <p class="text-xs text-gray-500 mt-0.5">${t.department || 'Кафедра не указана'}</p>
                <div class="flex flex-wrap gap-1.5 mt-3">
                    ${topicsHtml}
                </div>
                ${disciplinesHtml}
            </div>
            <div class="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between">
                <span class="text-xs text-gray-500">Публикаций: ${t.publications ? t.publications.length : 0}</span>
                <button onclick="openTeacherModal('${t.fio.replace(/'/g, "\\'")}')" class="bg-blue-600 text-white text-sm px-4 py-2 rounded-lg hover:bg-blue-700 transition">
                    Подробнее
                </button>
            </div>
        `;
        grid.appendChild(card);
    });
}

function openTeacherModal(fio) {
    const t = teachersData.find(item => item.fio === fio);
    if (!t) return;

    const modalContent = document.getElementById("modalContent");

    const topics = extractTopics(t.publications);
    const topicsHtml = topics.length > 0
        ? topics.map(i => `<span class="bg-indigo-50 text-indigo-700 text-xs px-3 py-1 rounded-full">${i}</span>`).join("")
        : '<p class="text-gray-400 text-sm">Темы не определены</p>';

    const disciplinesList = (t.disciplines && t.disciplines.length > 0)
        ? t.disciplines.map(d => `<li class="text-sm text-gray-700">${d}</li>`).join("")
        : '<p class="text-gray-400 text-sm">Нет данных</p>';

    const supervisedList = (t.supervised_works && t.supervised_works.length > 0)
        ? t.supervised_works.map(s => `<li class="text-sm text-gray-700 mb-2"><strong>${s.title}</strong> <span class="text-xs text-gray-500">(${s.year})</span><br><span class="text-xs text-blue-600">${s.type}</span></li>`).join("")
        : '<p class="text-gray-400 text-sm">Нет данных о руководстве работами</p>';

    const pubsList = (t.publications && t.publications.length > 0)
        ? t.publications.map(p => `
            <li class="mb-3 pb-3 border-b border-gray-100 last:border-0">
                <a href="${p.url}" target="_blank" class="text-blue-600 hover:underline font-medium text-sm block">${p.title}</a>
                <span class="text-xs text-gray-500">${p.year} — ${p.venue || ''}</span>
            </li>
        `).join("")
        : '<p class="text-gray-400 text-sm">Нет публикаций</p>';

    const pureLink = t.pure_profile_url && t.pure_profile_url !== "not_found"
        ? `<a href="${t.pure_profile_url}" target="_blank" class="text-blue-600 hover:underline text-sm font-medium">Профиль в Pure СПбГУ ↗</a>`
        : '';

    modalContent.innerHTML = `
        <div class="mb-6">
            <h2 class="text-2xl font-bold text-blue-900">${t.fio}</h2>
            <p class="text-sm text-gray-600 mt-1">${t.department || ''}</p>
            <div class="mt-2">${pureLink}</div>
        </div>

        <div class="space-y-6">
            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Направление научной деятельности</h4>
                <div class="flex flex-wrap gap-2">${topicsHtml}</div>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Преподаваемые дисциплины</h4>
                <ul class="list-disc list-inside space-y-1">${disciplinesList}</ul>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Руководство студенческими работами</h4>
                <ul class="space-y-2">${supervisedList}</ul>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Научные публикации (${t.publications ? t.publications.length : 0})</h4>
                <ul class="max-h-60 overflow-y-auto pr-2">${pubsList}</ul>
            </div>
        </div>
    `;

    document.getElementById("teacherModal").classList.remove("hidden");
    document.body.style.overflow = "hidden";
}

function closeModal() {
    document.getElementById("teacherModal").classList.add("hidden");
    document.body.style.overflow = "auto";
}

window.onclick = function(event) {
    const modal = document.getElementById("teacherModal");
    if (event.target === modal) {
        closeModal();
    }
}
