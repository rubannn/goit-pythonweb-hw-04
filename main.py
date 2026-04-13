import asyncio
import logging
import argparse
import aiofiles
import aiofiles.os
from pathlib import Path

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


async def copy_file(file_path: Path, output_folder: Path) -> None:
    """
    Копіює файл у підпапку цільової директорії на основі його розширення.

    :param file_path: Шлях до вихідного файлу.
    :param output_folder: Шлях до цільової директорії.
    """
    extension = file_path.suffix.lstrip(".").lower() or "no_extension"
    target_dir = output_folder / extension

    try:
        await aiofiles.os.makedirs(target_dir, exist_ok=True)

        target_path = target_dir / file_path.name

        # Якщо файл з таким іменем вже існує — додаємо суфікс
        if await aiofiles.os.path.exists(target_path):
            stem = file_path.stem
            suffix = file_path.suffix
            counter = 1
            while await aiofiles.os.path.exists(target_path):
                target_path = target_dir / f"{stem}_{counter}{suffix}"
                counter += 1

        async with aiofiles.open(file_path, "rb") as src:
            content = await src.read()

        async with aiofiles.open(target_path, "wb") as dst:
            await dst.write(content)

        logger.info(f"Скопійовано: {file_path} → {target_path}")

    except PermissionError:
        logger.error(f"Немає доступу до файлу: {file_path}")
    except OSError as e:
        logger.error(f"Помилка ОС при обробці {file_path}: {e}")
    except Exception as e:
        logger.error(f"Несподівана помилка при копіюванні {file_path}: {e}")


async def read_folder(source_folder: Path, output_folder: Path) -> None:
    """
    Рекурсивно читає всі файли у вихідній папці та запускає
    асинхронне копіювання кожного файлу до цільової директорії.

    :param source_folder: Шлях до вихідної директорії.
    :param output_folder: Шлях до цільової директорії.
    """
    if not await aiofiles.os.path.exists(source_folder):
        logger.error(f"Вихідна папка не існує: {source_folder}")
        return

    if not await aiofiles.os.path.isdir(source_folder):
        logger.error(f"Вказаний шлях не є директорією: {source_folder}")
        return

    tasks = []

    for item in Path(source_folder).rglob("*"):
        if item.is_file():
            tasks.append(copy_file(item, output_folder))

    if not tasks:
        logger.warning(f"У папці '{source_folder}' не знайдено жодного файлу.")
        return

    logger.info(f"Знайдено файлів для обробки: {len(tasks)}")
    await asyncio.gather(*tasks)
    logger.info("Сортування завершено.")


def parse_args() -> argparse.Namespace:
    """Парсинг аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        description="Асинхронне сортування файлів за розширенням."
    )
    parser.add_argument(
        "--source",
        type=str,
        required=True,
        help="Шлях до вихідної папки з файлами.",
    )
    parser.add_argument(
        "--output",
        type=str,
        required=True,
        help="Шлях до цільової папки для відсортованих файлів.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    source_path = Path(args.source).resolve()
    output_path = Path(args.output).resolve()

    logger.info(f"Джерело : {source_path}")
    logger.info(f"Призначення: {output_path}")

    asyncio.run(read_folder(source_path, output_path))
