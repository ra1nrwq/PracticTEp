import re
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import g4f
from g4f.client import Client 
from database import init_db, get_products 

app = FastAPI()
client = Client()

init_db() 

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

class Message(BaseModel):
    text: str
    user_id: str

user_memory = {}

def get_complete_logic(user_id, user_text):
    text = user_text.lower()
    products = get_products()
    catalog = {name.lower(): {"price": price, "desc": desc} for name, price, desc in products}
    
    if user_id not in user_memory:
        user_memory[user_id] = {
            "last_item": None, 
            "weight": None,
            "total_price": 0,
            "delivery_step": None, 
            "order_data": {}
        }
    
    mem = user_memory[user_id]

    if mem["delivery_step"] == "address":
        mem["order_data"]["address"] = user_text
        mem["delivery_step"] = "time"
        return "📍 Адрес записан. В какое время вам удобно принять курьера? (например, 'сегодня к 18:00')"

    if mem["delivery_step"] == "time":
        mem["order_data"]["time"] = user_text
        mem["delivery_step"] = "phone"
        return "⏰ Принято. И последний штрих: напишите ваш номер телефона для связи."

    if mem["delivery_step"] == "phone":
        mem["order_data"]["phone"] = user_text
        mem["delivery_step"] = None 
        res = (f"✅ **Заказ оформлен!**\n"
               f"📦 Товар: {mem['last_item'].capitalize()} ({mem['weight']} кг)\n"
               f"💰 Сумма: {mem['total_price']} тг\n"
               f"🏠 Адрес: {mem['order_data']['address']}\n"
               f"📞 Контакт: {mem['order_data']['phone']}\n\n"
               f"Наш менеджер из Аксу уже собирает вашу корзину! Спасибо за заказ! 🌱")
        return res

    if any(word in text for word in ["да", "оформляй", "заказываю", "купить", "доставь"]):
        if mem["last_item"] and mem["weight"]:
            mem["delivery_step"] = "address"
            return f"Отлично! Оформляем доставку на {mem['last_item']}. 🚛 Напишите ваш адрес в Аксу (улица, дом, квартира)."
        return "Я готов оформить заказ! Но сначала уточните, какой овощ и сколько кг вам нужно?"

    current_item = None
    for p_name in catalog:
        if p_name[:-1] in text:
            current_item = p_name
            mem["last_item"] = p_name
            break
    
    active_item = current_item or mem["last_item"]
    nums = re.findall(r'\d+', text)
    
    if nums and active_item:
        weight = int(nums[0])
        mem["weight"] = weight
        mem["total_price"] = weight * catalog[active_item]["price"]
        return (f"📊 **Итого:** {active_item.capitalize()}, {weight} кг выйдет на **{mem['total_price']} тг**.\n"
                f"Оформляем доставку на ваш адрес?")

    if any(word in text for word in ["хран", "температур", "градус"]):
        return "🌡️ Наши овощи любят прохладу (10-14°C). Помидоры лучше не класть в холодильник — так они ароматнее!"

    if any(word in text for word in ["тухл", "плох", "вял"]):
        return "⚠️ Нам очень жаль! Мы гарантируем замену товара в течение часа. Напишите, что именно не так."

    if any(word in text for word in ["привет", "начать", "можешь"]):
        return ("👋 Привет! Я помощник теплицы Аксу.\n"
                "Я могу:\n"
                "1️⃣ Посчитать цену (напишите '5 кг помидор')\n"
                "2️⃣ Оформить доставку до двери\n"
                "3️⃣ Рассказать, как хранить овощи свежими.\n\n"
                "Что вам подготовить?")

    return "Я вас слушаю! Можем посчитать заказ или оформить доставку. Просто напишите товар и вес."

@app.post("/chat")
async def chat(msg: Message):
    products_db = "\n".join([f"{n}: {p}тг" for n, p, d in get_products()])
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            provider=g4f.Provider.Blackbox,
            messages=[
                {"role": "system", "content": f"Ты менеджер Аксу. Прайс:\n{products_db}\nЕсли клиент хочет купить - передай управление локальной логике, ответив коротко."},
                {"role": "user", "content": msg.text}
            ]
        )
        answer = response.choices[0].message.content
        if answer and len(answer) > 10 and "оформ" not in answer.lower():
            return {"response": answer}
    except:
        pass 

    return {"response": get_complete_logic(msg.user_id, msg.text)}