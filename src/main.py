import asyncio
import argparse
import logging
from pathlib import Path
import shutil


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Async sorter: копіює файли з source в output за розширенням"
    )
    parser.add_argument(
        "source",
        help="Шлях до вихідної папки з файлами"
    )
    parser.add_argument(
        "output",
        help="Шлях до цільової папки для відсортованих файлів"
    )
    return parser.parse_args()


async def copy_file(src: Path, dst_root: Path) -> None:
    try:
        suffix = "".join(src.suffixes) or "no_extension"
        folder_name = suffix.lstrip(".") if suffix != "no_extension" else suffix

        target_dir = dst_root / folder_name
        target_dir.mkdir(parents=True, exist_ok=True)

        dst_path = target_dir / src.name

        await asyncio.to_thread(shutil.copy2, src, dst_path)

        logger.info("Copied %s -> %s", src, dst_path)
    except Exception as e:
        logger.error("Error copying %s: %s", src, e)


async def read_folder(src_dir: Path, dst_root: Path) -> None:
    tasks: list[asyncio.Future] = []

    try:
        for item in src_dir.iterdir():
            if item.is_dir():
                tasks.append(read_folder(item, dst_root))
            elif item.is_file():
                tasks.append(copy_file(item, dst_root))
    except Exception as e:
        logger.error("Error reading directory %s: %s", src_dir, e)

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


async def async_main() -> None:
    args = parse_args()
    source = Path(args.source)
    output = Path(args.output)

    if not source.exists() or not source.is_dir():
        logger.error("Source '%s' не існує або не є директорією", source)
        return

    try:
        output.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error("Не вдалося створити output '%s': %s", output, e)
        return

    logger.info("Починаємо сортування з %s до %s", source, output)
    await read_folder(source, output)
    logger.info("Сортування завершено")


def main() -> None:
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        logger.warning("Перервано користувачем")
    except Exception as e:
        logger.error("Fatal error: %s", e)


if __name__ == "__main__":
    main()