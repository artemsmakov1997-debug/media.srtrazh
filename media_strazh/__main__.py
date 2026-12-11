import argparse
import json
from pathlib import Path
import sqlite3
import sys

from .analysis import analyze
from .evaluation import evaluate
from .publishing import build_site
from .browser import DEFAULT_RUNTIME, prepare_runtime
from .photo_runtime import DEFAULT_PHOTO_RUNTIME, prepare_photo_runtime
from .photo_ai_runtime import DEFAULT_AI_RUNTIME, prepare_ai_runtime
from .server import serve
from .collector import collect_once, reanalyze_current, reextract_current, selected_sources, watch
from .storage import DEFAULT_DB, Store, collection_lock, utcnow
from .sources import SOURCES, resolve_source


def main():
    parser = argparse.ArgumentParser(description="МЕДИА.СТРАЖ: анализ признаков в русскоязычных новостях")
    commands = parser.add_subparsers(dest="command", required=True)
    article = commands.add_parser("analyze", help="Проанализировать текст из файла или stdin")
    article.add_argument("--file", type=Path, help="UTF-8 текст статьи; иначе используется stdin")
    article.add_argument("--title", default="")
    article.add_argument("--source", default="")
    web = commands.add_parser("serve", help="Запустить локальный API и форму анализа")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8001)
    web.add_argument("--db", type=Path, default=DEFAULT_DB)
    evaluation = commands.add_parser("evaluate", help="Оценить кандидатов на полностью размеченном JSONL")
    evaluation.add_argument("--file", type=Path, required=True)
    benchmark = commands.add_parser("prepare-benchmark", help="Подготовить слепой корпус для ручной проверки")
    benchmark.add_argument("--db", type=Path, default=DEFAULT_DB)
    benchmark.add_argument("--output", type=Path, required=True)
    benchmark.add_argument("--size", type=int, default=240)
    benchmark.add_argument("--seed", default="pilot-2026-1")
    assessment = commands.add_parser("evaluate-benchmark", help="Оценить подтверждённые человеком фрагменты и атрибуцию")
    assessment.add_argument("--file", type=Path, required=True)
    assessment.add_argument("--split", choices=("development", "holdout"), default="development")
    assessment.add_argument("--manifest", type=Path, help="Исходный manifest.json; по умолчанию рядом с разметкой")
    for name, description in (("collect", "Собрать и проанализировать новости один раз"),
                              ("watch", "Проверять ленты и анализировать новости по расписанию")):
        collection = commands.add_parser(name, help=description)
        collection.add_argument("--db", type=Path, default=DEFAULT_DB)
        collection.add_argument("--source", action="append", choices=list(SOURCES),
                                help="Повторите для нескольких источников; по умолчанию весь реестр сайтов и каналов")
        collection.add_argument("--feed", action="append", metavar="ID=HTTPS_URL",
                                help="Заменить URL ленты в пределах разрешённых адресов источника")
        collection.add_argument("--limit", type=int, default=5, help="Максимум загрузок на источник за цикл")
        collection.add_argument("--revisit-seconds", type=int, default=3600)
        if name == "watch":
            collection.add_argument("--interval", type=int, default=300, help="Пауза между циклами, секунды")
        else:
            collection.add_argument("--time-budget-seconds", type=int,
                                    help="Лимит длительности цикла; при исчерпании сохранить частичный результат")
            collection.add_argument("--retry-now", action="store_true",
                                    help="Повторить ошибочные запросы после исправления доступа/настроек")
            collection.add_argument("--verbose", action="store_true")
    status = commands.add_parser("status", help="Показать состояние автоматического сбора")
    status.add_argument("--db", type=Path, default=DEFAULT_DB)
    registry = commands.add_parser("sources", help="Показать реестр сайтов и Telegram-каналов для сбора")
    registry.add_argument("--db", type=Path, default=DEFAULT_DB)
    export = commands.add_parser("export-corpus", help="Экспортировать собранные статьи для ручной разметки")
    export.add_argument("--db", type=Path, default=DEFAULT_DB)
    export.add_argument("--output", type=Path, help="Новый JSONL-файл; по умолчанию stdout")
    publish = commands.add_parser("build-site", help="Собрать статический сайт с подборкой реальных результатов")
    publish.add_argument("--db", type=Path, default=DEFAULT_DB)
    publish.add_argument("--output", type=Path, default=Path("_site"))
    publish.add_argument("--limit", type=int, default=100)
    publish.add_argument("--runtime-dir", type=Path, default=DEFAULT_RUNTIME)
    publish.add_argument("--photo-runtime-dir", type=Path, help="Проверенный локальный пакет модели фото")
    publish.add_argument("--photo-ai-runtime-dir", type=Path, help="Проверенный локальный детектор генерации")
    browser = commands.add_parser("prepare-browser", help="Загрузить проверенный движок ручного анализа для сайта")
    browser.add_argument("--output", type=Path, default=DEFAULT_RUNTIME)
    browser.add_argument("--archive", type=Path, help="Проверенный архив npm для установки без повторной загрузки")
    photo = commands.add_parser("prepare-photo", help="Загрузить проверенную локальную модель анализа фото")
    photo.add_argument("--output", type=Path, default=DEFAULT_PHOTO_RUNTIME)
    photo.add_argument("--archive", type=Path)
    photo_ai = commands.add_parser("prepare-photo-ai", help="Загрузить проверенный локальный детектор генерации фото")
    photo_ai.add_argument("--output", type=Path, default=DEFAULT_AI_RUNTIME)
    photo_ai.add_argument("--archive", type=Path)
    photo_ai.add_argument("--model", type=Path)
    reextract = commands.add_parser("reextract", help="Повторно извлечь текст из сохранённых HTML без загрузки сайтов")
    reextract.add_argument("--db", type=Path, default=DEFAULT_DB)
    reextract.add_argument("--source", action="append", choices=list(SOURCES))
    reextract.add_argument("--outdated-only", action="store_true", help="Извлечь только версии со старым extractor_version")
    reanalyze = commands.add_parser("reanalyze", help="Пересчитать сохранённые тексты новой версией правил без загрузки сайтов")
    reanalyze.add_argument("--db", type=Path, default=DEFAULT_DB)
    reanalyze.add_argument("--source", action="append", choices=list(SOURCES))
    mining = commands.add_parser("lexicon-report",
                                 help="Отчёт по словарю на сохранённом корпусе: влияние на долю, выборка и кандидаты")
    mining.add_argument("--db", type=Path, default=DEFAULT_DB)
    mining.add_argument("--output", type=Path, default=Path("exports/lexicon-report"))
    mining.add_argument("--top", type=int, default=300, help="Число слов-кандидатов в каждом списке")
    mining.add_argument("--samples", type=int, default=200, help="Размер случайной выборки срабатываний для проверки")
    lexicon_summary = commands.add_parser("lexicon-summary", help="Краткая сводка отчёта по словарю в Markdown")
    lexicon_summary.add_argument("--input", type=Path, required=True)
    lexicon_summary.add_argument("--summary", type=Path, help="Дописать в файл (например, $GITHUB_STEP_SUMMARY)")
    args = parser.parse_args()
    try:
        if args.command == "serve":
            serve(args.host, args.port, args.db)
            return 0
        if args.command == "analyze":
            text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
            result = analyze({"title": args.title, "text": text, "source": args.source})
        elif args.command == "evaluate":
            with args.file.open(encoding="utf-8") as corpus:
                result = evaluate(json.loads(line) for line in corpus if line.strip())
        elif args.command == "prepare-benchmark":
            from .benchmark import prepare_benchmark
            if not args.db.is_file():
                raise ValueError("База корпуса не найдена.")
            with Store(args.db) as store:
                result = prepare_benchmark(store, args.output, args.size, args.seed)
        elif args.command == "evaluate-benchmark":
            from .benchmark import evaluate_benchmark
            manifest = json.loads((args.manifest or args.file.with_name("manifest.json")).read_text(encoding="utf-8"))
            with args.file.open(encoding="utf-8") as corpus:
                result = evaluate_benchmark([json.loads(line) for line in corpus if line.strip()], args.split, manifest)
        elif args.command in {"collect", "watch"}:
            overrides = {}
            for item in args.feed or []:
                key, separator, value = item.partition("=")
                if not separator or not value or key in overrides:
                    raise ValueError("Используйте уникальные параметры --feed ID=HTTPS_URL.")
                overrides[key] = value
            sources = selected_sources(args.source, overrides)
            if args.command == "watch":
                watch(args.db, sources, args.interval, args.limit, args.revisit_seconds)
                return 0
            with collection_lock(args.db), Store(args.db) as store:
                if args.retry_now:
                    store.retry_now([source.id for source in sources], utcnow())
                logger = (lambda event: print(json.dumps(event, ensure_ascii=False), flush=True)) if args.verbose else None
                result = collect_once(store, sources, args.limit, args.revisit_seconds, log=logger,
                                      time_budget_seconds=args.time_budget_seconds)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["success"] else 1
        elif args.command == "status":
            with Store(args.db) as store:
                result = store.status()
        elif args.command == "sources":
            saved = {}
            if args.db.is_file():
                with Store(args.db) as store:
                    saved = {row["source_id"]: row["feed_url"] for row in store.status()["sources"]}
            sources = [resolve_source(source, saved.get(source.id)) for source in SOURCES.values()]
            result = {"sources": [{"id": source.id, "name": source.name,
                                   "publisher_id": source.publisher, "platform": source.platform,
                                   "feed_url": source.feed_url, "channel": source.channel,
                                   "configuration_error": source.configuration_error}
                                  for source in sources]}
        elif args.command == "build-site":
            with Store(args.db) as store:
                result = build_site(store, args.output, args.limit, args.runtime_dir, photo_runtime_dir=args.photo_runtime_dir, photo_ai_runtime_dir=args.photo_ai_runtime_dir)
        elif args.command == "lexicon-report":
            from .mining import corpus_report, write_report
            if not args.db.is_file():
                raise ValueError(f"База {args.db} не найдена.")
            with Store(args.db) as store:
                result = write_report(corpus_report(store, args.top, args.samples), args.output)
        elif args.command == "lexicon-summary":
            from .mining import summary_markdown
            text = summary_markdown(json.loads(args.input.read_text(encoding="utf-8")))
            print(text)
            if args.summary:
                with args.summary.open("a", encoding="utf-8") as handle:
                    handle.write(text)
            return 0
        elif args.command == "prepare-browser":
            result = prepare_runtime(args.output, args.archive)
        elif args.command == "prepare-photo":
            result = prepare_photo_runtime(args.output, args.archive)
        elif args.command == "prepare-photo-ai":
            result = prepare_ai_runtime(args.output, args.archive, args.model)
        elif args.command in {"reextract", "reanalyze"}:
            with collection_lock(args.db), Store(args.db) as store:
                result = (reextract_current(store, args.source, outdated_only=args.outdated_only)
                          if args.command == "reextract" else reanalyze_current(store, args.source))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["success"] else 1
        else:
            with Store(args.db) as store:
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
                    with args.output.open("x", encoding="utf-8") as output:
                        for row in store.export_corpus():
                            output.write(json.dumps(row, ensure_ascii=False) + "\n")
                else:
                    for row in store.export_corpus():
                        print(json.dumps(row, ensure_ascii=False))
            return 0
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
