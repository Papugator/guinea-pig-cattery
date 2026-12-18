// ==========================================================================
// КОНФИГУРАЦИЯ СВЯЗИ (Укажи свои реальные контакты)
// ==========================================================================
const TELEGRAM_USERNAME = ""; // Без знака @ (например: ivan_pigs)
const WHATSAPP_PHONE    = "";   // Номер телефона с семеркой, без плюса и пробелов

let allPigs = [];

// [DRY PRINCIPLE]: Загрузка списка свинок из базы данных API
async function loadPigs() {
    try {
        const response = await fetch('/api/pigs');
        if (!response.ok) {
            throw new Error(`Ошибка HTTP: ${response.status}`);
        }
        allPigs = await response.json();
        renderGrid(allPigs);
    } catch (err) {
        console.error("Ошибка загрузки данных из API:", err);
    }
}

// [DRY PRINCIPLE]: Универсальный рендер карточек каталога
function renderGrid(pigs) {
    const grid = document.getElementById("pigs-grid");
    if (!grid) return;
    
    grid.innerHTML = "";

    if (pigs.length === 0) {
        grid.innerHTML = `<p class="col-span-full text-center text-stone-400 py-12">Свинок пока нет в базе или не найдено по фильтру.</p>`;
        return;
    }

    pigs.forEach(pig => {
        const card = document.createElement("div");
        card.className = "group bg-white rounded-3xl overflow-hidden border border-stone-200/80 shadow-sm hover:shadow-xl transition-all duration-300 flex flex-col";
        
        const isAvailable = pig.status === "В наличии";
        const badgeColor = isAvailable ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-800";

        // Подготовка автотекста для связи
        const textMessage = `Здравствуйте! Меня заинтересовала свинка #${pig.id} "${pig.name}" (${pig.breed}, ${pig.price} ₽). Подскажите, свободна ли она?`;
        const encodedText = encodeURIComponent(textMessage);

        const tgLink = `https://t.me/${TELEGRAM_USERNAME}?text=${encodedText}`;
        const waLink = `https://wa.me/${WHATSAPP_PHONE}?text=${encodedText}`;

        card.innerHTML = `
            <div class="relative overflow-hidden h-64 bg-stone-100">
                <img src="${pig.image_url}" alt="${pig.name}" class="w-full h-full object-cover group-hover:scale-105 transition duration-500">
                <span class="absolute top-4 right-4 px-3 py-1 rounded-full text-xs font-semibold ${badgeColor} backdrop-blur-md shadow-sm">
                    ${pig.status}
                </span>
            </div>
            <div class="p-6 flex flex-col flex-grow justify-between">
                <div>
                    <div class="flex justify-between items-baseline mb-2">
                        <h3 class="text-xl font-bold text-stone-900">
                            ${pig.name} <span class="text-xs font-normal text-stone-400">#${pig.id}</span>
                        </h3>
                        <span class="text-lg font-black text-primary">${pig.price.toLocaleString()} ₽</span>
                    </div>
                    <div class="flex gap-2 text-xs text-stone-500 mb-3">
                        <span class="bg-stone-100 px-2.5 py-1 rounded-lg font-medium">${pig.breed}</span>
                        <span class="bg-stone-100 px-2.5 py-1 rounded-lg font-medium">${pig.gender}</span>
                        <span class="bg-stone-100 px-2.5 py-1 rounded-lg font-medium">${pig.age}</span>
                    </div>
                    <p class="text-xs text-stone-600 line-clamp-2">${pig.description || 'Ласковый малыш из домашнего питомника.'}</p>
                </div>

                <!-- Кнопки связи -->
                <div class="mt-6 pt-4 border-t border-stone-100">
                    <p class="text-[11px] font-semibold uppercase tracking-wider text-stone-400 mb-2.5">Забронировать через:</p>
                    <div class="grid grid-cols-2 gap-2">
                        <a href="${tgLink}" target="_blank" 
                           class="py-2.5 px-3 bg-[#2AABEE] hover:bg-[#229ED9] text-white rounded-xl text-xs font-semibold transition flex items-center justify-center gap-1.5 shadow-sm">
                            <i data-lucide="send" class="w-3.5 h-3.5"></i> Telegram
                        </a>
                        <a href="${waLink}" target="_blank" 
                           class="py-2.5 px-3 bg-[#25D366] hover:bg-[#1EBE5D] text-white rounded-xl text-xs font-semibold transition flex items-center justify-center gap-1.5 shadow-sm">
                            <i data-lucide="message-circle" class="w-3.5 h-3.5"></i> WhatsApp
                        </a>
                    </div>
                </div>
            </div>
        `;
        grid.appendChild(card);
    });

    if (window.lucide) {
        lucide.createIcons();
    }
}

// Фильтры пород
document.querySelectorAll(".filter-btn").forEach(btn => {
    btn.addEventListener("click", (e) => {
        document.querySelectorAll(".filter-btn").forEach(b => {
            b.classList.remove("active", "bg-white", "shadow-sm");
            b.classList.add("text-stone-600");
        });
        e.target.classList.add("active", "bg-white", "shadow-sm");
        e.target.classList.remove("text-stone-600");

        const filter = e.target.dataset.filter;
        const filtered = filter === "all" ? allPigs : allPigs.filter(p => p.breed === filter);
        renderGrid(filtered);
    });
});

// Запуск при загрузке страницы
document.addEventListener("DOMContentLoaded", () => {
    loadPigs();
});