(() => {
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const format = value => {
    const d = new Date(value);
    return Number.isFinite(d.getTime()) ? new Intl.DateTimeFormat('ru-RU', {
      timeZone: 'Europe/Moscow', dateStyle: 'short', timeStyle: 'short'
    }).format(d) + ' МСК' : 'Время не сохранено';
  };
  const link = url => {
    const a = node('a', 'Смотреть источник');
    try {
      const u = new URL(url);
      if (u.protocol !== 'https:') return node('span', 'Ссылка недоступна');
      a.href = u.href; a.target = '_blank'; a.rel = 'noopener noreferrer';
    } catch { return node('span', 'Ссылка недоступна'); }
    return a;
  };
  const button = (text, action, cls = '') => {
    const el = node('button', text, 'pro-button ' + cls);
    el.type = 'button'; el.addEventListener('click', action);
    return el;
  };
  const empty = (target, text) => target.replaceChildren(node('p', text, 'pro-empty'));
  const normalize = value => String(value || '').normalize('NFKC').toLowerCase().replace(/ё/g, 'е');
  const searchField = (id, label) => {
    const field = node('label', undefined, 'pro-search'), input = node('input');
    input.type = 'search'; input.id = id; input.placeholder = label; input.setAttribute('aria-label', label);
    input.autocomplete = 'off'; field.append(input); return {field, input};
  };
  const comparisonNote = 'Фрагмент, на котором основано описание смыслового акцента. Проверьте его по источнику; выделение не доказывает манипуляцию.';
  let noteSequence = 0;
  function renderSegments(parent, segments, tag, note) {
    for (const part of segments || []) {
      const el = node(part.changed ? tag : 'span', part.text);
      if (part.changed && tag === 'mark') {
        el.title = part.explanation || comparisonNote;
        el.tabIndex = 0;
        if (note?.id) el.setAttribute('aria-describedby', note.id);
        const explain = () => { if (note) {note.textContent = el.title;note.hidden = false;} };
        el.addEventListener('click', explain);
        el.addEventListener('focus', explain);
        el.addEventListener('keydown', event => {
          if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); explain(); }
        });
      }
      parent.append(el);
    }
  }
  // Separate native dialogs allow returning from a publication to the full story.
  // Escape applies to the topmost native dialog; keep Tab within its controls.
  const dialogs = [];
  let previousOverflow;
  let scrollLocked = false;
  function restoreScroll() {
    if (scrollLocked && !dialogs.some(item => item.open)) {
      document.body.style.overflow = previousOverflow;
      scrollLocked = false;
    }
  }
  function closeDialog(dialog) { dialog.close(); restoreScroll(); }
  function createDialog(id) {
    const dialog = node('dialog', undefined, 'pro-dialog');
    dialog.id = id;
    const head = node('header', undefined, 'pro-dialog-head');
    const title = node('h2'); title.id = id + 'Title';
    dialog.setAttribute('aria-labelledby', title.id);
    const close = button('×', () => closeDialog(dialog), 'pro-dialog-close');
    close.setAttribute('aria-label', 'Закрыть окно');
    head.append(title, close);
    const body = node('div', undefined, 'pro-dialog-body');
    dialog.append(head, body); document.body.append(dialog); dialogs.push(dialog);
    dialog.addEventListener('keydown', event => {
      if (event.key !== 'Tab') return;
      const controls = [...dialog.querySelectorAll('button, a[href], [tabindex="0"]')]
        .filter(el => !el.disabled && el.getClientRects().length);
      const first = controls[0], last = controls.at(-1);
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    });
    dialog.addEventListener('click', event => {
      const rect = dialog.getBoundingClientRect();
      if (event.target === dialog && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) closeDialog(dialog);
    });
    dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(dialog); });
    dialog.addEventListener('close', restoreScroll);
    return {dialog, title, body, close};
  }
  function show(view) {
    if (!scrollLocked) previousOverflow = document.body.style.overflow;
    view.body.scrollTop = 0;
    view.dialog.showModal(); scrollLocked = true; document.body.style.overflow = 'hidden'; view.close.focus();
  }
  const allView = createDialog('proStoryModal');
  const detailView = createDialog('proPublicationModal');
  function openPublication(item) {
    detailView.title.textContent = item.source || 'Публикация';
    const meta = node('div', undefined, 'pro-meta');
    meta.append(node('time', format(item.published_at)));
    const note = node('p', 'Выделены фрагменты, на которых основано описание акцентов. Сравниваются заголовок и начало сохранённого текста; это не доказательство манипуляции или намерения автора.', 'pro-explanation');
    note.setAttribute('aria-live', 'polite');
    const headline = node('h3', undefined, 'pro-detail-headline');
    renderSegments(headline, item.phrases || [{text: item.title, changed: false}], 'mark', note);
    const body = node('div', undefined, 'pro-publication-text');
    if (item.text) {
      if (Array.isArray(item.text_phrases) && item.text_phrases.map(p => p.text).join('') === item.text) renderSegments(body, item.text_phrases, 'mark', note);
      else body.textContent = item.text;
    } else body.append(node('p', 'Текст публикации пока не сохранён. Доступны заголовок и ссылка на источник.', 'pro-empty'));
    const footer = node('footer', undefined, 'pro-source-actions'); footer.append(link(item.url));
    const focus = node('p', item.focus || '', 'pro-focus');
    detailView.body.replaceChildren(meta, headline, focus, node('p', item.focus_explanation || '', 'pro-focus-description'), note, node('p', 'Доступный сохранённый текст', 'eyebrow'), body, footer);
    show(detailView);
  }
  function headlineCard(item) {
    const cell = node('article', undefined, 'pro-headline');
    const meta = node('div', undefined, 'pro-meta');
    meta.append(node('span', item.source), node('time', format(item.published_at)));
    const text = item.title || (item.phrases || []).map(p => p.text).join('');
    const title = node('h3'), note = node('p', '', 'pro-inline-note');note.hidden = true;note.id = 'proRowNote' + (++noteSequence);note.setAttribute('role', 'status');
    if (item.phrases?.map(p => p.text).join('') === text) renderSegments(title, item.phrases, 'mark', note);
    else title.textContent = text;
    const more = button('Подробнее', () => openPublication(item), 'pro-publication-more');
    more.setAttribute('aria-haspopup', 'dialog');
    const content = node('div', undefined, 'pro-headline-content');
    if (item.title_source === 'post_excerpt') content.append(node('span', 'Начало поста', 'pro-excerpt-label'));
    content.append(title);
    content.append(note);
    const footer = node('div', undefined, 'pro-headline-foot');
    if (item.focus) {
      const focus = node('span', item.focus, 'pro-focus');
      focus.title = item.focus_explanation || '';
      footer.append(focus);
    }
    footer.append(more);
    cell.append(meta, content, footer);
    return cell;
  }
  function openStory(story) {
    allView.title.textContent = story.title;
    const grid = node('div', undefined, 'pro-grid');
    for (const item of story.items) grid.append(headlineCard(item));
    allView.body.replaceChildren(grid); show(allView);
  }
  const stories = document.getElementById('storiesContent');
  const history = document.getElementById('historyContent');
  function comparison(axes) {
    const details = node('details', undefined, 'pro-comparison-details');
    const choices = node('div', undefined, 'pro-axes');
    const examples = node('div', undefined, 'pro-examples');
    examples.setAttribute('aria-live', 'polite');
    function select(axis) {
      choices.querySelectorAll('button').forEach((choice, i) => choice.setAttribute('aria-pressed', axes[i] === axis));
      examples.replaceChildren();
      for (const item of axis.items) {
        const row = node('div', undefined, 'pro-example');
        row.append(node('strong', item.source));
        const text = node('div');
        text.append(node('span', item.accent));
        if (item.evidence) {
          text.append(node('q', item.evidence.quote),
            node('span', item.evidence.field === 'title' ? 'Заголовок' : 'Начало текста', 'pro-evidence-scope'));
        }
        row.append(text);
        examples.append(row);
      }
    }
    for (const axis of axes) {
      if (axes.length === 1) choices.append(node('strong', axis.label));
      else choices.append(button(axis.label, () => select(axis), 'pro-axis'));
    }
    select(axes[0]);
    details.append(node('summary', 'Сравнить акценты по цитатам'), choices, examples);
    return details;
  }

  function storyCard(story, items) {
    const card = node('article', undefined, 'pro-story');
    const head = node('header', undefined, 'pro-story-heading');
    const meta = node('div', undefined, 'pro-meta');
    if (story.topic) meta.append(node('span', story.topic, 'eyebrow'));
    const count = story.items.length, last = count % 10, hundred = count % 100;
    const unit = last === 1 && hundred !== 11 ? 'публикация' :
      last >= 2 && last <= 4 && !(hundred >= 12 && hundred <= 14) ? 'публикации' : 'публикаций';
    meta.append(node('span', count + ' ' + unit, 'pro-story-count'));
    head.append(meta, node('h3', story.title));
    const grid = node('div', undefined, 'pro-grid');
    for (const item of items.slice(0, 3)) grid.append(headlineCard(item));
    card.append(head, grid);
    if (count > 3) {
      const all = button('Показать все', () => openStory(story), 'pro-show-all');
      all.setAttribute('aria-haspopup', 'dialog');
      head.append(all);
    }
    if (story.comparison?.length) card.append(comparison(story.comparison));
    return card;
  }

  function mountStories(data) {
    const search = searchField('storySearch', 'Сюжет, СМИ или фраза');
    const toolbar = node('div', undefined, 'pro-toolbar'), count = node('p', '', 'pro-result-count'), list = node('div');
    count.setAttribute('role', 'status');
    toolbar.append(search.field, count);
    stories.replaceChildren(toolbar, list);
    function render() {
      list.replaceChildren();
      const query = normalize(search.input.value.trim());
      for (const story of data) {
        // Keep the matching outlet visible even if it was outside the first three.
        const matched = item => normalize([item.source, item.title, item.focus].join(' ')).includes(query);
        if (!normalize([story.title, story.topic].join(' ')).includes(query) && !story.items.some(matched)) continue;
        const items = query ? [...story.items].sort((a,b) => Number(matched(b)) - Number(matched(a))) : story.items;
        list.append(storyCard(story, items));
      }
      count.textContent = 'Сюжетов: ' + list.childElementCount;
      if (!list.childElementCount) empty(list, data.length ? 'По этому запросу сюжетов нет. Попробуйте другое название или СМИ.' :
        'Пока нет достаточно близких политических публикаций с различимыми смысловыми акцентами.');
    }
    search.input.addEventListener('input', render);
    render();
  }

  function pair(version, compact) {
    const row = node('div', undefined, 'pro-diff');
    for (const [key, label, tag] of [['before', 'Было', 'del'], ['after', 'Стало', 'ins']]) {
      const col = node('div', undefined, 'pro-version'), time = node('time', format(version[key + '_at']));
      time.title = 'Время фиксации версии сборщиком, а не точный момент правки редакцией';
      const heading = node('header', undefined, 'pro-version-heading');
      heading.append(node('strong', label), time);
      const body = node('p');
      const segments = version[key];
      if (!compact) renderSegments(body, segments, tag);
      else {
        for (const part of segments.filter(part => part.changed)) {
          if (body.childNodes.length) body.append(' … ');
          body.append(node(tag, part.text));
        }
        if (!body.childNodes.length) body.append(node('span', key === 'before' ? 'Фрагмент добавлен' : 'Фрагмент удалён', 'muted'));
      }
      col.append(heading, body);
      row.append(col);
    }
    return row;
  }

  function revision(item, versions, initial, compact) {
    const card = node('article', undefined, 'pro-revision');
    const head = node('header', undefined, 'pro-revision-head');
    const meta = node('div', undefined, 'pro-meta');
    const kind = node('span');
    meta.append(node('strong', item.source), kind);
    head.append(meta);
    const reasons = node('div', undefined, 'pro-revision-reasons');
    const content = node('div', undefined, 'pro-revision-content');
    let current = initial;
    function choose(version) {
      current = version;
      kind.textContent = version.kind === 'title' ? 'Заголовок' : 'Текст';
      reasons.replaceChildren();
      for (const reason of version.significance.reasons || []) {
        const tag = node('span', reason.label);
        tag.title = reason.explanation;
        reasons.append(tag);
      }
      content.replaceChildren();
      if (version.kind === 'text' && version.title) content.append(node('h3', version.title));
      content.append(reasons, pair(version, compact.checked));
    }
    if (versions.length > 1) {
      const field = node('div', undefined, 'pro-version-switcher'), select = node('select');
      select.setAttribute('aria-label', 'Сохранённая версия публикации');
      versions.forEach((v, index) => {
        const option = node('option', 'Правка ' + (index + 1) + ' из ' + versions.length + ' · ' + format(v.after_at));
        option.value = String(index);
        select.append(option);
      });
      select.value = String(versions.indexOf(initial));
      select.addEventListener('change', () => choose(versions[Number(select.value)]));
      field.append(select);
      head.append(field);
    }
    choose(initial);
    const actions = node('footer', undefined, 'pro-source-actions');
    const follow = item.follow_up;
    if (follow?.saved_versions_only) {
      const copy = follow.status === 'details_added'
        ? 'В сохранённой версии от ' + format(follow.observed_at) + ' распознано новое уточнение причины или последствий. Достоверность сообщения не проверялась.'
        : follow.status === 'not_observed'
        ? 'Между ' + format(follow.first_at) + ' и ' + format(follow.observed_at) + ' новое конкретное уточнение в сохранённых версиях не распознано. Оно могло выйти отдельно.' : '';
      if (copy) {
        const details = node('details', undefined, 'pro-follow-up-details');
        details.append(node('summary', 'Уточнения по версиям'), node('p', copy, 'pro-explanation pro-follow-up'));
        actions.append(details);
      }
    }
    actions.append(link(item.url));
    card.append(head, content, actions);
    return {card, refresh: () => choose(current)};
  }
  function mountHistory(data) {
    const filters = node('div', undefined, 'pro-filter'), source = node('select'), kind = node('select');
    source.id = 'historySource'; kind.id = 'historyKind';
    const search = searchField('historySearch', 'Найти публикацию');
    filters.append(search.field);
    for (const [select, label, options] of [
      [source, 'Издание', [['', 'Все издания'], ...[...new Set(data.map(x => x.source))].map(x => [x, x])]],
      [kind, 'Что изменилось', [['', 'Все правки'], ['title', 'Заголовок'], ['text', 'Текст']]]
    ]) {
      select.setAttribute('aria-label', label);
      for (const [value, text] of options) {
        const opt = node('option', text);
        opt.value = value;
        select.append(opt);
      }
      filters.append(select);
    }
    const list = node('div'), count = node('p', '', 'pro-result-count'), tools = node('div', undefined, 'pro-history-tools');
    count.setAttribute('role', 'status');
    const toggle = node('label'), compact = node('input');
    compact.type = 'checkbox';
    toggle.append(compact, 'Только изменения');
    tools.append(count, toggle);
    const policy = node('details', undefined, 'pro-history-policy');
    policy.append(node('summary', 'Какие правки здесь показаны'), node('p', 'Содержательные правки меняют числа, даты, участников, результат события, отрицание, уверенность, источник или оценку. Корректура — оформление, пробелы, ё/е, очевидные опечатки и равнозначные варианты записи. Например, «2 → 3 погибших» меняет данные, а «30.11.2026 → 30 ноября 2026» — оформление. Пограничные переформулировки автоматически не показываются. Время означает фиксацию версии сборщиком.'));
    history.replaceChildren(filters, tools, list, policy);
    const rows = [];
    function render() {
      list.replaceChildren();
      rows.length = 0;
      const query = normalize(search.input.value.trim());
      for (const item of data) {
        if (source.value && item.source !== source.value) continue;
        const versions = item.versions.filter(v => v.significance?.kind === 'content' && (!kind.value || v.kind === kind.value));
        const match = versions.slice().reverse().find(v => normalize([item.source, v.title,
          ...[v.before, v.after].map(parts => parts.map(p => p.text).join(''))].join(' ')).includes(query));
        if (!match) continue;
        const row = revision(item, versions, match, compact);
        rows.push(row);
        list.append(row.card);
      }
      if (!rows.length) empty(list, data.length ? 'Публикаций с такими правками не найдено. Измените запрос или фильтры.' :
        'Значимых правок пока не зафиксировано. Корректура и изменения без достаточных содержательных оснований здесь не показываются.');
      count.textContent = 'Публикаций: ' + rows.length;
    }
    compact.addEventListener('change', () => rows.forEach(row => row.refresh()));
    source.addEventListener('change', render);
    kind.addEventListener('change', render);
    search.input.addEventListener('input', render);
    render();
  }

  async function load() {
    try {
      const response = await fetch('data/pro.json', {cache: 'no-store'});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (data.schema_version !== 'pro-evidence-2.0' || !Array.isArray(data.stories) || !Array.isArray(data.history)) throw Error();
      mountStories(data.stories);
      mountHistory(data.history);
    } catch {
      for (const target of [stories, history]) {
        empty(target, 'Данные сейчас недоступны. Повторить загрузку можно кнопкой ниже.');
        target.append(button('Повторить загрузку', load));
      }
    }
  }
  load();
})();
