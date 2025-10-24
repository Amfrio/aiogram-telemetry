import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

from aiogram_telemetry import TelemetryConfig, setup_telemetry, track

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


@track("heavy_handler", attrs={"feature": "onboarding"})
async def heavy_handler(message: Message) -> None:
    await asyncio.sleep(0.2)
    await message.answer("Heavy work done!")


async def main() -> None:
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()

    cfg = TelemetryConfig()
    await setup_telemetry(dp, cfg)

    @dp.message(Command("start"))
    async def handle_start(message: Message) -> None:
        await message.answer("Hello from aiogram-telemetry example!")

    @dp.message(F.text == "heavy")
    async def handle_heavy(message: Message) -> None:
        await heavy_handler(message)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
