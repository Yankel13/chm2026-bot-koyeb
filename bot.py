import asyncio
import json
import os
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ============================================
# НАСТРОЙКИ (ЗАМЕНИТЕ НА ВАШИ)
# ============================================
BOT_TOKEN = "ВАШ_ТОКЕН_ОТ_BOTFATHER"
ADMIN_ID = ВАШ_ID_В_TELEGRAM  # число, без кавычек

DATA_FILE = "predictions.json"

# Список матчей (добавьте все 72)
matches_data = [
    {"id": 1, "name": "Мексика — ЮАР", "coef1": 1.42, "coefX": 4.40, "coef2": 8.50},
    {"id": 2, "name": "Южная Корея — Чехия", "coef1": 2.65, "coefX": 3.10, "coef2": 2.90},
    {"id": 3, "name": "Канада — Босния и Герцеговина", "coef1": 1.80, "coefX": 3.70, "coef2": 4.60},
    # ... добавьте остальные 69 матчей
]

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"users": {}, "results": {}, "scores": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_winner(score):
    try:
        g1, g2 = map(int, score.split("-"))
        return "1" if g1 > g2 else "X" if g1 == g2 else "2"
    except:
        return None

def calculate_points(pred_score, real_score, exact_coef, match):
    if pred_score == real_score:
        return exact_coef
    pred_winner = get_winner(pred_score)
    real_winner = get_winner(real_score)
    if pred_winner == real_winner:
        if real_winner == "1":
            return match["coef1"]
        elif real_winner == "X":
            return match["coefX"]
        else:
            return match["coef2"]
    return 0

# ========== КОМАНДЫ ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()
    if user_id not in data["users"]:
        await update.message.reply_text(
            "🏆 Добро пожаловать в турнир прогнозов ЧМ-2026!\n\n"
            "Введите ваше имя (как оно будет отображаться в рейтинге):"
        )
    else:
        await update.message.reply_text(
            "🏆 Главное меню:\n\n"
            "/predict - сделать прогноз на матч\n"
            "/my - мои прогнозы\n"
            "/rating - таблица лидеров\n"
            "/results - результаты матчей"
        )

async def handle_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    name = update.message.text.strip()
    data = load_data()
    if user_id not in data["users"]:
        data["users"][user_id] = {"name": name, "predictions": {}}
        save_data(data)
        await update.message.reply_text(f"✅ Отлично, {name}! Теперь вы можете делать прогнозы.\n\n/predict - сделать прогноз")
    else:
        await update.message.reply_text("Вы уже зарегистрированы. Используйте /predict для прогнозов.")

async def predict(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()
    if user_id not in data["users"]:
        await update.message.reply_text("Сначала зарегистрируйтесь: отправьте ваше имя.")
        return
    predictions = data["users"][user_id].get("predictions", {})
    remaining_matches = [m for m in matches_data if str(m["id"]) not in predictions]
    if not remaining_matches:
        await update.message.reply_text("✅ Вы уже сделали прогнозы на все матчи!")
        return
    match = remaining_matches[0]
    context.user_data["current_match"] = match
    await update.message.reply_text(
        f"📅 Матч {match['id']}/{len(matches_data)}: {match['name']}\n\n"
        f"Коэффициенты:\n"
        f"П1: {match['coef1']} | X: {match['coefX']} | П2: {match['coef2']}\n\n"
        f"Введите ваш прогноз в формате:\n"
        f"`2 - 0` или `1 - 1`",
        parse_mode="Markdown"
    )

async def handle_prediction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    score = update.message.text.strip()
    data = load_data()
    if not (score.replace(" ", "").replace("-", "").isdigit() and "-" in score):
        await update.message.reply_text("❌ Неверный формат. Используйте: `2 - 0` или `1 - 1`", parse_mode="Markdown")
        return
    if "current_match" not in context.user_data:
        await update.message.reply_text("Начните прогноз с /predict")
        return
    match = context.user_data["current_match"]
    if "predictions" not in data["users"][user_id]:
        data["users"][user_id]["predictions"] = {}
    data["users"][user_id]["predictions"][str(match["id"])] = score
    save_data(data)
    predictions = data["users"][user_id]["predictions"]
    remaining_matches = [m for m in matches_data if str(m["id"]) not in predictions]
    if remaining_matches:
        next_match = remaining_matches[0]
        context.user_data["current_match"] = next_match
        await update.message.reply_text(
            f"✅ Прогноз на матч '{match['name']}' сохранён: {score}\n\n"
            f"📅 Следующий матч {next_match['id']}/{len(matches_data)}: {next_match['name']}\n\n"
            f"Коэффициенты:\n"
            f"П1: {next_match['coef1']} | X: {next_match['coefX']} | П2: {next_match['coef2']}\n\n"
            f"Введите прогноз:"
        )
    else:
        await update.message.reply_text(
            f"✅ Прогноз на матч '{match['name']}' сохранён: {score}\n\n"
            f"🏆 Поздравляем! Вы сделали прогнозы на все {len(matches_data)} матчей!\n\n"
            f"Следите за результатами: /results"
        )
        context.user_data.pop("current_match", None)

async def my_predictions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()
    if user_id not in data["users"]:
        await update.message.reply_text("Сначала зарегистрируйтесь: отправьте ваше имя.")
        return
    predictions = data["users"][user_id].get("predictions", {})
    if not predictions:
        await update.message.reply_text("Вы ещё не сделали ни одного прогноза. Используйте /predict")
        return
    text = "📋 *Ваши прогнозы:*\n\n"
    for match in matches_data:
        if str(match["id"]) in predictions:
            text += f"• {match['name']}: {predictions[str(match['id'])]}\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    scores = {}
    for user_id, user_data in data["users"].items():
        total = 0
        for match_id, pred_score in user_data.get("predictions", {}).items():
            if match_id in data["results"]:
                real_result = data["results"][match_id]
                match = next((m for m in matches_data if str(m["id"]) == match_id), None)
                if match:
                    points = calculate_points(
                        pred_score,
                        real_result["score"],
                        real_result["exact_coef"],
                        match
                    )
                    total += points
        scores[user_id] = total
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    text = "🏆 *ТАБЛИЦА ЛИДЕРОВ*\n\n"
    for i, (user_id, points) in enumerate(sorted_scores[:10], 1):
        name = data["users"].get(user_id, {}).get("name", "Неизвестно")
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, "  ")
        text += f"{medal} {i}. {name} — {points:.1f} очков\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["results"]:
        await update.message.reply_text("Пока нет завершённых матчей. Результаты появятся после ввода админом команды /result")
        return
    text = "📊 *Результаты сыгранных матчей:*\n\n"
    for match_id, result in data["results"].items():
        match = next((m for m in matches_data if str(m["id"]) == match_id), None)
        if match:
            text += f"• {match['name']}: {result['score']} (коэф {result['exact_coef']})\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def admin_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ У вас нет прав для этой команды.")
        return
    try:
        args = update.message.text.split(maxsplit=4)
        if len(args) < 5:
            await update.message.reply_text(
                "❌ Неверный формат. Используйте:\n"
                "`/result Название матча 2 - 0 35.00`\n\n"
                "Пример: `/result Мексика — ЮАР 2 - 0 35.00`",
                parse_mode="Markdown"
            )
            return
        match_name = args[1]
        score = f"{args[2]} {args[3]}"
        exact_coef = float(args[4])
        match = next((m for m in matches_data if m["name"] == match_name), None)
        if not match:
            await update.message.reply_text(f"❌ Матч '{match_name}' не найден в списке.")
            return
        data = load_data()
        data["results"][str(match["id"])] = {"score": score, "exact_coef": exact_coef}
        save_data(data)
        await update.message.reply_text(
            f"✅ Результат матча '{match_name}' сохранён: {score} (коэф {exact_coef})\n\n"
            f"Очки будут пересчитаны автоматически."
        )
        for user_id, user_data in data["users"].items():
            if str(match["id"]) in user_data.get("predictions", {}):
                pred_score = user_data["predictions"][str(match["id"])]
                points = calculate_points(
                    pred_score, score, exact_coef,
                    {"coef1": match["coef1"], "coefX": match["coefX"], "coef2": match["coef2"]}
                )
                try:
                    await context.bot.send_message(
                        int(user_id),
                        f"📊 Матч '{match_name}':\n"
                        f"Ваш прогноз: {pred_score}\n"
                        f"Реальный счёт: {score}\n"
                        f"Вы получили: {points:.1f} очков!"
                    )
                except:
                    pass
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("predict", predict))
    app.add_handler(CommandHandler("my", my_predictions))
    app.add_handler(CommandHandler("rating", rating))
    app.add_handler(CommandHandler("results", results))
    app.add_handler(CommandHandler("result", admin_result))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_name))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_prediction))
    print("🤖 Бот запущен на Koyeb...")
    app.run_polling()

if __name__ == "__main__":
    main()