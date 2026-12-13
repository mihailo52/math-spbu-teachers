let teachersData = [];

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

    // Обработчик ввода в строку поиска
    document.getElementById("searchInput").addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().trim();
        const filtered = teachersData.filter(t => {
            const fio = (t.fio || "").toLowerCase();
            const dept = (t.department || "").toLowerCase();
            const interests = (t.interests || []).join(" ").toLowerCase();
            const disciplines = (t.disciplines || []).join(" ").toLowerCase();
            return fio.includes(query) || dept.includes(query) || interests.includes(query) || disciplines.includes(query);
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

        // Если у преподавателя нет явных интересов – используем первые 4 дисциплины как proxy‑интересы
const derivedInterests = (t.interests && t.interests.length > 0)
    ? t.interests
    : (t.disciplines && t.disciplines.length > 0 ? t.disciplines.slice(0, 4) : []);
const interestsHtml = derivedInterests.length > 0
    ? derivedInterests.map(tag => `<span class="bg-blue-50 text-blue-700 text-xs px-2.5 py-1 rounded-full">${tag}</span>`).join("")
    : '<span class="text-gray-400 text-xs">Интересы не указаны</span>';

        const disciplinesHtml = (t.disciplines && t.disciplines.length > 0)
            ? `<p class="text-sm text-gray-600 mt-2"><strong>Дисциплины:</strong> ${t.disciplines.slice(0, 3).join(", ")}${t.disciplines.length > 3 ? '...' : ''}</p>`
            : '';

        card.innerHTML = `
            <div>
                <h3 class="font-bold text-lg text-blue-900">${t.fio}</h3>
                <p class="text-xs text-gray-500 mt-0.5">${t.department || 'Кафедра не указана'}</p>
                <div class="flex flex-wrap gap-1.5 mt-3">
                    ${interestsHtml}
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

    // Деривируем "чем занимается" из дисциплин и тем публикаций
    const derivedInterests = (t.interests && t.interests.length > 0)
        ? t.interests
        : (t.disciplines && t.disciplines.length > 0 ? t.disciplines.slice(0, 6) : []);
    const interestsList = derivedInterests.length > 0
        ? derivedInterests.map(i => `<span class="bg-blue-50 text-blue-700 text-xs px-3 py-1 rounded-full">${i}</span>`).join("")
        : '<p class="text-gray-400 text-sm">Нет данных</p>';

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

    // Генерируем краткое описание "чем занимается" на основе дисциплин и названий публикаций
    const descParts = [];
    if (t.disciplines && t.disciplines.length > 0) {
        descParts.push(`Преподаёт: ${t.disciplines.slice(0, 3).join(", ")}.`);
    }
    if (t.publications && t.publications.length > 0) {
        const pubTitles = t.publications.map(p => p.title).join(" ").toLowerCase();
        const topicKeywords = ["машинное обучение", "нейронные сети", "оптимизация", "анализ данных", "алгоритм", "программирование", "базы данных", "веб", "математическое моделирование", "статистика", "искусственный интеллект", "компьютерное зрение", "обработка естественного языка", "распределенные системы", "кибербезопасность", "теория вероятностей", "дифференциальные уравнения", "численные методы"];
        const foundTopics = topicKeywords.filter(kw => pubTitles.includes(kw));
        if (foundTopics.length > 0) {
            descParts.push(`Научные интересы включают: ${foundTopics.join(", ")}.`);
        }
    }
    const description = descParts.length > 0 ? descParts.join(" ") : "Информация о направлении деятельности уточняется.";

    modalContent.innerHTML = `
        <div class="mb-6">
            <h2 class="text-2xl font-bold text-blue-900">${t.fio}</h2>
            <p class="text-sm text-gray-600 mt-1">${t.department || ''}</p>
            <div class="mt-2">${pureLink}</div>
        </div>

        <div class="bg-blue-50 border border-blue-100 rounded-lg p-4 mb-6">
            <h4 class="font-semibold text-blue-900 mb-1">Чем занимается</h4>
            <p class="text-sm text-gray-700">${description}</p>
        </div>

        <div class="space-y-6">
            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Научные интересы и ключевые слова</h4>
                <div class="flex flex-wrap gap-2">${interestsList}</div>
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
