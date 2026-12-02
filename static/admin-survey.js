(() => {
  const copy = {
    ru: {
      eyebrow: 'ПАНЕЛЬ АДМИНИСТРАТОРА', title: 'Результаты опроса',
      intro: 'Анонимные ответы из подключённой таблицы Google Sheets.', refresh: 'Обновить',
      loading: 'Загружаем ответы…', updated: 'Обновлено', total: 'Всего ответов',
      yes: 'Готовы попробовать', maybe: 'Пока рассматривают', topCampus: 'Больше всего ответов',
      universities: 'Университеты', budgets: 'Месячный бюджет', challenges: 'Сложности при поиске',
      features: 'Самые полезные функции', responses: 'Ответы участников',
      date: 'Дата', university: 'Вуз', stage: 'Этап поиска', budget: 'Бюджет',
      challenge: 'Сложность', feature: 'Функция', intent: 'Попробуют UniNest', comment: 'Комментарий',
      empty: 'В таблице пока нет ответов.', error: 'Не удалось загрузить ответы из таблицы.',
      searching: 'Ищу сейчас', recent: 'Искал(а) недавно', planning: 'Планирую переезд', exploring: 'Пока изучаю варианты',
      under_75000: 'До 75 000 ₸', '75000_100000': '75–100 тыс. ₸', '100000_150000': '100–150 тыс. ₸', over_150000: 'Свыше 150 000 ₸', not_sure: 'Пока не знаю',
      price: 'Высокая цена', distance: 'Далеко от вуза', trust: 'Доверие к объявлениям', roommates: 'Поиск соседа', availability: 'Мало доступных вариантов', other: 'Другое',
      total_cost: 'Полная стоимость', campus_route: 'Маршрут до кампуса', verified_listings: 'Проверенные объявления', roommate_search: 'Поиск соседа', chat: 'Чат с владельцем',
      yesValue: 'Да', maybeValue: 'Возможно', noValue: 'Нет', noComment: '—', count: 'ответов'
    },
    en: {
      eyebrow: 'ADMIN DASHBOARD', title: 'Survey results',
      intro: 'Anonymous responses from the connected Google Sheet.', refresh: 'Refresh',
      loading: 'Loading responses…', updated: 'Updated', total: 'Total responses',
      yes: 'Would try UniNest', maybe: 'Still considering', topCampus: 'Most responses',
      universities: 'Universities', budgets: 'Monthly budget', challenges: 'Housing search challenges',
      features: 'Most useful features', responses: 'Participant responses',
      date: 'Date', university: 'University', stage: 'Search stage', budget: 'Budget',
      challenge: 'Challenge', feature: 'Feature', intent: 'Would try UniNest', comment: 'Comment',
      empty: 'There are no responses in the sheet yet.', error: 'Could not load responses from the sheet.',
      searching: 'Searching now', recent: 'Searched recently', planning: 'Planning to move', exploring: 'Just exploring',
      under_75000: 'Under ₸75,000', '75000_100000': '₸75k–100k', '100000_150000': '₸100k–150k', over_150000: 'Over ₸150,000', not_sure: 'Not sure yet',
      price: 'High prices', distance: 'Far from campus', trust: 'Trust in listings', roommates: 'Finding a roommate', availability: 'Few available options', other: 'Other',
      total_cost: 'Total monthly cost', campus_route: 'Campus route', verified_listings: 'Verified listings', roommate_search: 'Roommate search', chat: 'Owner chat',
      yesValue: 'Yes', maybeValue: 'Maybe', noValue: 'No', noComment: '—', count: 'responses'
    },
    kz: {
      eyebrow: 'ӘКІМШІ БӨЛІМІ', title: 'Сауалнама нәтижелері',
      intro: 'Қосылған Google Sheets кестесіндегі анонимді жауаптар.', refresh: 'Жаңарту',
      loading: 'Жауаптар жүктелуде…', updated: 'Жаңартылды', total: 'Барлық жауап',
      yes: 'UniNest қолданып көреді', maybe: 'Әлі ойланып жүр', topCampus: 'Жауап ең көп түскен ЖОО',
      universities: 'Университеттер', budgets: 'Айлық бюджет', challenges: 'Баспана іздеу қиындығы',
      features: 'Пайдалы функциялар', responses: 'Қатысушылар жауаптары',
      date: 'Күні', university: 'ЖОО', stage: 'Іздеу кезеңі', budget: 'Бюджет',
      challenge: 'Қиындық', feature: 'Функция', intent: 'UniNest қолданып көре ме', comment: 'Пікір',
      empty: 'Кестеде әзірге жауап жоқ.', error: 'Кестеден жауаптарды жүктеу мүмкін болмады.',
      searching: 'Қазір іздеп жүрмін', recent: 'Жақында іздедім', planning: 'Көшуді жоспарлап жүрмін', exploring: 'Әзірге қарап жүрмін',
      under_75000: '75 000 ₸ дейін', '75000_100000': '75–100 мың ₸', '100000_150000': '100–150 мың ₸', over_150000: '150 000 ₸ жоғары', not_sure: 'Әзірге белгісіз',
      price: 'Бағаның жоғарылығы', distance: 'ЖОО-дан алыс', trust: 'Хабарландыруға сенім', roommates: 'Көрші іздеу', availability: 'Қолжетімді нұсқа аз', other: 'Басқа',
      total_cost: 'Толық айлық баға', campus_route: 'Кампусқа жол', verified_listings: 'Тексерілген хабарландыру', roommate_search: 'Көрші іздеу', chat: 'Иесімен чат',
      yesValue: 'Иә', maybeValue: 'Мүмкін', noValue: 'Жоқ', noComment: '—', count: 'жауап'
    }
  };

  const labels = {
    university: { SDU: 'SDU University', KBTU: 'KBTU', KazNU: 'КазНУ / KazNU', other: 'Other / Басқа' }
  };
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
  const getLang = () => {
    const value = localStorage.getItem('un-lang') || 'ru';
    return copy[value] ? value : 'ru';
  };
  const display = (key, value, lang) => {
    if (key === 'university') return labels.university[value] || value || '—';
    if (key === 'try_service') return copy[lang][value === 'yes' ? 'yesValue' : value === 'no' ? 'noValue' : 'maybeValue'];
    return copy[lang][value] || value || '—';
  };
  const formatDate = (value, lang) => {
    if (!value) return '—';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : lang === 'kz' ? 'kk-KZ' : 'ru-RU', { day: 'numeric', month: 'short', year: 'numeric' }).format(date);
  };
  const countBy = (rows, key, lang) => {
    const counts = new Map();
    rows.forEach(row => {
      const value = row[key] || 'other';
      const label = display(key, value, lang);
      counts.set(label, (counts.get(label) || 0) + 1);
    });
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  };
  const bars = (title, values, total) => `
    <section class="admin-survey-chart"><h3>${escapeHtml(title)}</h3>
      ${values.length ? values.map(([label, count]) => `<div class="admin-survey-bar-row"><div class="admin-survey-bar-label"><span>${escapeHtml(label)}</span><b>${count}</b></div><div class="admin-survey-track"><i style="width:${Math.max(5, Math.round(count / Math.max(total, 1) * 100))}%"></i></div></div>`).join('') : '<div class="admin-survey-no-data">—</div>'}
    </section>`;

  function render(target, result, lang) {
    const t = copy[lang];
    const rows = Array.isArray(result.responses) ? result.responses : [];
    const yes = rows.filter(row => row.try_service === 'yes').length;
    const maybe = rows.filter(row => row.try_service === 'maybe').length;
    const universities = countBy(rows, 'university', lang);
    const mainUniversity = universities[0]?.[0] || '—';
    const records = rows.map(row => {
      const university = `${display('university', row.university, lang)}${row.university === 'other' && row.university_other ? ` · ${row.university_other}` : ''}`;
      const comment = row.comment ? escapeHtml(row.comment) : t.noComment;
      return `<tr><td>${escapeHtml(formatDate(row.submitted_at, lang))}</td><td>${escapeHtml(university)}</td><td>${escapeHtml(display('housing_stage', row.housing_stage, lang))}</td><td>${escapeHtml(display('budget_band', row.budget_band, lang))}</td><td>${escapeHtml(display('main_challenge', row.main_challenge, lang))}</td><td>${escapeHtml(display('useful_feature', row.useful_feature, lang))}</td><td><span class="admin-survey-answer ${row.try_service === 'yes' ? 'is-yes' : row.try_service === 'no' ? 'is-no' : ''}">${escapeHtml(display('try_service', row.try_service, lang))}</span></td><td class="admin-survey-comment">${comment}</td></tr>`;
    }).join('');
    const timestamp = new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : lang === 'kz' ? 'kk-KZ' : 'ru-RU', { hour: '2-digit', minute: '2-digit' }).format(new Date());
    const budgetValues = countBy(rows, 'budget_band', lang);
    const challengeValues = countBy(rows, 'main_challenge', lang);
    const featureValues = countBy(rows, 'useful_feature', lang);
    target.innerHTML = `
      <div class="admin-survey-heading"><div><span class="admin-survey-eyebrow"><i></i>${escapeHtml(t.eyebrow)}</span><h2>${escapeHtml(t.title)}</h2><p>${escapeHtml(t.intro)}</p></div><button class="admin-survey-refresh" type="button" data-survey-refresh><i data-lucide="refresh-cw"></i><span>${escapeHtml(t.refresh)}</span></button></div>
      <div class="admin-survey-metrics">
        <article class="admin-survey-metric is-primary"><span>${escapeHtml(t.total)}</span><strong>${Number(result.total ?? rows.length)}</strong><small>${escapeHtml(t.updated)} · ${escapeHtml(timestamp)}</small></article>
        <article class="admin-survey-metric"><span>${escapeHtml(t.yes)}</span><strong>${yes}<small> / ${rows.length}</small></strong><div class="admin-survey-mini-track"><i style="width:${rows.length ? Math.round(yes / rows.length * 100) : 0}%"></i></div></article>
        <article class="admin-survey-metric"><span>${escapeHtml(t.maybe)}</span><strong>${maybe}<small> / ${rows.length}</small></strong><div class="admin-survey-mini-track is-mint"><i style="width:${rows.length ? Math.round(maybe / rows.length * 100) : 0}%"></i></div></article>
        <article class="admin-survey-metric"><span>${escapeHtml(t.topCampus)}</span><strong class="admin-survey-campus">${escapeHtml(mainUniversity)}</strong><small>${universities[0] ? `${universities[0][1]} ${escapeHtml(t.count)}` : escapeHtml(t.noComment)}</small></article>
      </div>
      <div class="admin-survey-chart-grid">${bars(t.universities, universities, rows.length)}${bars(t.budgets, budgetValues, rows.length)}${bars(t.challenges, challengeValues, rows.length)}${bars(t.features, featureValues, rows.length)}</div>
      <section class="admin-survey-table-card"><div class="admin-survey-table-head"><div><h3>${escapeHtml(t.responses)}</h3><span>${rows.length} ${escapeHtml(t.count)}</span></div></div>
        ${rows.length ? `<div class="admin-survey-table-wrap"><table><thead><tr><th>${escapeHtml(t.date)}</th><th>${escapeHtml(t.university)}</th><th>${escapeHtml(t.stage)}</th><th>${escapeHtml(t.budget)}</th><th>${escapeHtml(t.challenge)}</th><th>${escapeHtml(t.feature)}</th><th>${escapeHtml(t.intent)}</th><th>${escapeHtml(t.comment)}</th></tr></thead><tbody>${records}</tbody></table></div>` : `<div class="admin-survey-empty">${escapeHtml(t.empty)}</div>`}
      </section>`;
    target.querySelector('[data-survey-refresh]')?.addEventListener('click', () => load(target));
    window.lucide?.createIcons();
  }

  async function load(target) {
    const lang = getLang();
    target.classList.add('is-loading');
    const t = copy[lang];
    target.innerHTML = `<div class="admin-survey-loading"><span class="admin-survey-spinner"></span>${escapeHtml(t.loading)}</div>`;
    try {
      const response = await fetch('/api/admin/survey', { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || t.error);
      render(target, result, lang);
    } catch (error) {
      target.innerHTML = `<div class="admin-survey-error"><strong>${escapeHtml(t.error)}</strong><span>${escapeHtml(error.message || '')}</span><button type="button" data-survey-retry>${escapeHtml(t.refresh)}</button></div>`;
      target.querySelector('[data-survey-retry]')?.addEventListener('click', () => load(target));
    } finally {
      target.classList.remove('is-loading');
    }
  }

  function attachIfAdmin() {
    const target = document.getElementById('admin-survey-dashboard');
    if (!target || target.dataset.started) return false;
    target.dataset.started = 'true';
    load(target);
    return true;
  }

  const observer = new MutationObserver(() => {
    if (attachIfAdmin()) observer.disconnect();
  });
  const site = document.getElementById('site');
  if (site) observer.observe(site, { childList: true, subtree: true });
  attachIfAdmin();
})();
