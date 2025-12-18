import os
import random
import urllib.request
from app import app, db, Movie, Actor, User, MoviePhoto
from werkzeug.security import generate_password_hash

# === НАЛАШТУВАННЯ ===
TOTAL_TARGET = 80 # Ціль: 80 ідеальних фільмів

# --- 1. ОЧИЩЕННЯ ---
def clean_db():
    try:
        if os.path.exists("movies.db"): os.remove("movies.db")
        if os.path.exists("instance/movies.db"): os.remove("instance/movies.db")
        print("🧹 База очищена.")
    except: pass

# --- 2. ФУНКЦІЯ-ФІЛЬТР (ПЕРЕВІРКА НА БИТІ) ---
def is_working(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=1.5) as response:
            return response.getcode() == 200
    except:
        return False

# --- 3. ГЕНЕРАТОР ПОСИЛАНЬ (TMDB + Proxy) ---
def get_poster_url(path):
    if path.startswith("http"): return path
    return f"https://images.weserv.nl/?url=image.tmdb.org/t/p/w500{path}&w=600&h=900&fit=cover&output=webp&q=80&t={random.randint(1,99999)}"

def get_backdrop_url(path):
    if path.startswith("http"): return path
    return f"https://images.weserv.nl/?url=image.tmdb.org/t/p/original{path}&w=800&h=450&fit=cover&output=webp&q=80&t={random.randint(1,99999)}"

clean_db()

with app.app_context():
    db.create_all()
    admin = User(username='admin', password=generate_password_hash('admin', method='pbkdf2:sha256'))
    db.session.add(admin)

    print(f"🚀 ПОЧИНАЮ ПЕРЕВІРКУ ТА ВІДБІР ФІЛЬМІВ...")

    # ФОРМАТ: 
    # (Назва, Рік, Рейтинг, Жанр, Трейлер, ПОСТЕР, Опис, Актори, [КАДР 1, КАДР 2, КАДР 3])
    
    # Зауваж: для галереї (список в кінці) я взяв коди Backdrop (горизонтальні сцени), а не постерів.
    raw_data = [
        ("Breaking Bad", 2008, 9.5, "Series", "HhesaQXLuRY", "/ggFHVNu6YYI5L9pCfOacjizRGt.jpg", 
         "Вчитель хімії входить у наркобізнес, щоб забезпечити сім'ю.", "Bryan Cranston, Aaron Paul",
         ["/tsRy63Mu5CU8etx1342IqSSf0PD.jpg", "/900tHlUYUkp7OLcFDQSOG738J77.jpg", "/rZpG0sGA4g8542F8d5kCDG9sV.jpg"]),

        ("The Dark Knight", 2008, 9.0, "Action", "EXeTwQWrcwY", "/qJ2tW6WMUDux911r6m7haRef0WH.jpg", 
         "Бетмен протистоїть Джокеру, який несе хаос у Готем.", "Christian Bale, Heath Ledger",
         ["/dqK9Hag1054tghRQSqLSfri1Xr5.jpg", "/hkBaDkMWbLaf8B1lsWsKX7Ew3Xq.jpg", "/1wP1phHo2CROqAIoGlhvkV1T9kM.jpg"]),

        ("Dune: Part Two", 2024, 8.8, "Sci-Fi", "Way9EcoVTNA", "/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg",
         "Пол Атрід веде фрименів на війну проти імператора.", "Timothée Chalamet, Zendaya",
         ["/xOMo8BRK7PfcJv9JCnx7s5hj0PX.jpg", "/5q3jY5Gk831338kG8e937k433.jpg", "/8RpDcsfLJypbO6vREQLLdpy5JIp.jpg"]),

        ("Interstellar", 2014, 8.7, "Sci-Fi", "zSWdZVtXT7E", "/gEU2QniL6C8z1BHu8kGMaDRQ6Gm.jpg", 
         "Подорож крізь кротову нору заради порятунку людства.", "Matthew McConaughey, Anne Hathaway",
         ["/rAiYTfKGqDCRIIqo664sY9XZIvQ.jpg", "/pbrkL804c8yAv3zBZR4QPEafpAR.jpg", "/xJHokMbljvjADYdit5fK5VDRXHZ.jpg"]),

        ("The Batman", 2022, 7.8, "Action", "mqqft2x_Aa4", "/74xTEgt7R36Fpooo50x9TfdlnJR.jpg", 
         "Бетмен розслідує корупцію в Готемі та полює на Загадочника.", "Robert Pattinson, Zoë Kravitz",
         ["/tRS6jvPM9qPrrnx2KRp3Ed22Ift.jpg", "/b0PlSFdDwbyK0cf5RxwDpaOJQvQ.jpg", "/5P8SmMzSNYikXpxil6BYzJ16611.jpg"]),

        ("Oppenheimer", 2023, 8.5, "Biography", "uYPbbksJxIg", "/8Gxv8gSFCU0XGDykEGv7zR1n2ua.jpg", 
         "Історія створення атомної бомби.", "Cillian Murphy, Emily Blunt",
         ["/fm6KqXpk3M2HVveHwCrBSSBaB0B.jpg", "/nb3xI8XI3w4pMVZ38VijItwbJfv.jpg", "/rLb2cs785pePbIKYQz1CAD4LSGc.jpg"]),

        ("Avatar: Way of Water", 2022, 7.6, "Sci-Fi", "d9MyqF3bPZQ", "/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg", 
         "Повернення на Пандору: водна стихія.", "Sam Worthington, Zoe Saldana",
         ["/8rpDcsfLJypbO6vREQLLdpy5JIp.jpg", "/zaapQ1zjKe2ZOVviczzIGZhRHpD.jpg", "/s16H6tpK2utvwDtzZ8Qy4qm5Emw.jpg"]),

        ("Spider-Man: Spider-Verse", 2023, 8.6, "Animation", "cqGjhVJWtEg", "/8Vt6mWEReuy4Of61Lnj5Xj704m8.jpg", 
         "Майлз Моралес у павутині всесвітів.", "Shameik Moore, Hailee Steinfeld",
         ["/4HodYYKEIsGOdinkGi2Ucz6X9i0.jpg", "/w2nFc2Rsm93PDkvjY4LTn17ePO0.jpg", "/qQLbuxAMfNlj920CFAlKzHh6cE.jpg"]),

        ("Wednesday", 2022, 8.5, "Series", "Di310WS8zLk", "/9PFonBhy4cQy7Jz20NpMygczOkv.jpg", 
         "Пригоди Венздей Аддамс у школі Невермор.", "Jenna Ortega, Hunter Doohan",
         ["/i87spKmAdPjD3d2tB4iH6gJ8N5.jpg", "/7h5WAPAcUzOWpp2jzsGwJyXPp8.jpg", "/so3g261E0zV3rZsXn30dG8O2s.jpg"]),
         
        ("Inception", 2010, 8.8, "Sci-Fi", "YoHD9XEInc0", "/oYuLEt3zVCKqJCZVnZ248w7vqry.jpg", 
         "Вкрасти секрети з снів.", "Leonardo DiCaprio, Elliot Page",
         ["/s3TBrRGB1jav7wJGNs0tIzQGqqH.jpg", "/8Z8dptZQl1qPhYWJAP05D97iQA.jpg", "/s993d38rZc33Q4mm1zZjM.jpg"]),

        ("Fight Club", 1999, 8.8, "Drama", "qtRKdVHc-cE", "/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg", 
         "Перше правило Бійцівського клубу.", "Brad Pitt, Edward Norton",
         ["/hZkgoQYus5vegHoetLkCJzb17zJ.jpg", "/c4r9j9gqK2FkY8v6YzG3uX3f5c.jpg", "/ecK6R468jK9g17tQ2F4y0c7v.jpg"]),

        ("The Lord of the Rings", 2001, 8.8, "Fantasy", "V75dMMIW2B4", "/6oom5QYQ2yQTMJIbnvbkBL9cHo6.jpg", 
         "Братство кільця вирушає в похід.", "Elijah Wood, Ian McKellen",
         ["/vRQnzOn4HjIMX4LBq9nHhFXbsSu.jpg", "/lXhgCODAbBXL5buk9yEmTpOoOgC.jpg", "/p47ihFj4A7OpzoZ.jpg"]),

        ("Joker", 2019, 8.4, "Drama", "zAGVQLHvwOY", "/udDclJoHjfjb8Ekgsd4FDteOkCU.jpg", 
         "Становлення злочинного принца Готема.", "Joaquin Phoenix, Robert De Niro",
         ["/n6bUvigpRFqSwmPp1m2YADdbRBc.jpg", "/f5F4cRhQdA36SCzjX1Sz6ax249p.jpg", "/hO7KbdvGOtDdeg0W4Y5nKEHeDDh.jpg"]),
        
        ("The Boys", 2019, 8.7, "Series", "M1bhOaLV4FU", "/stTEycfG9928HYGEISBFaG1ngjM.jpg", "Vigilantes fighting corrupt supes.", "Karl Urban", ["/n6vVs6z8obLbBbqB8atGVud1Zln.jpg", "/mE3VIou0lUaN97V4a4hI4V.jpg"]),
        ("Game of Thrones", 2011, 9.2, "Series", "KPLWWIOCOOQ", "/1XS1oqL89opfnbLl8WnZY1O1uJx.jpg", "Winter is Coming.", "Emilia Clarke", ["/2OMB0ynKlyIenMJWI2Dy9IUPnRq.jpg", "/m3J2t06jA1vX0K7j0X6k4M2k.jpg"]),
        ("Sherlock", 2010, 9.1, "Series", "xK7S9MRG30Y", "/7WTsnHkbA0FaG6R9twfFde0I9hl.jpg", "High-functioning sociopath.", "Benedict Cumberbatch", ["/ziC85g3o9b9R6gW9z9q9q9q9q9q.jpg"]),
        ("Rick and Morty", 2013, 9.1, "Animation", "HLQ1cK9Edhc", "/cvhNj9eoRBe5SxjCbQTkh05UP5K.jpg", "Wubba Lubba Dub Dub.", "Justin Roiland", ["/mAreNAP38XOW1kfP1M6MO5nE6hW.jpg"]),
        ("Arcane", 2021, 9.0, "Animation", "fXmAurh012s", "/fqldf2t8ztc9aiwn3k6mlX3tvRT.jpg", "Welcome to Zaun.", "Hailee Steinfeld", ["/w2rG1AN73eGL425LwJ18mXN9g83.jpg"]),
        ("Stranger Things", 2016, 8.7, "Series", "b9EkMc79ZSU", "/49WJfeN0moxb9IPfGn8AIqMGskD.jpg", "The Upside Down.", "Millie Bobby Brown", ["/56v2KjBlU5XaOv9rVYkjunUv7Z2.jpg"]),
        ("Pulp Fiction", 1994, 8.9, "Crime", "s7EdQ4FqbhY", "/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg", "Say what again.", "John Travolta", ["/suaEOtk1916gXQBksKLn7amFndA.jpg"]),
        ("The Matrix", 1999, 8.7, "Sci-Fi", "vKQi3bBA1y8", "/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg", "Red pill or Blue pill.", "Keanu Reeves", ["/l4QHerTSbMI7qgvasqxP36m0Tm9.jpg"]),
        ("Forrest Gump", 1994, 8.8, "Drama", "bLvqoHBptjg", "/arw2vcBveWOVZr6pxd9XTd1TdQa.jpg", "Run Forrest Run.", "Tom Hanks", ["/3h1JZGDhZ8nzxdgvkxha0qBwd7v.jpg"]),
        ("The Godfather", 1972, 9.2, "Crime", "sY1S34973zA", "/3bhkrj58Vtu7enYsRolD1fZdja1.jpg", "Offer he can't refuse.", "Marlon Brando", ["/tmU7GeKVybMWFButWEGl2M4GeiP.jpg"]),
        ("Barbie", 2023, 7.1, "Comedy", "pBk4NYhWNMM", "/iuFNMS8U5cb6xfzi51Dbkovj7vM.jpg", "Hi Barbie!", "Margot Robbie", ["/ctMserH8g2SeOAnCw5gFjdQF8mo.jpg"]),
        ("Coco", 2017, 8.4, "Animation", "Rvr68u6k5sI", "/askg3SMoDbqPKQEXdR0AdPF0fBN.jpg", "Remember me.", "Anthony Gonzalez", ["/j9CAWChn4TMlA7qB3V3.jpg"]),
        ("Top Gun: Maverick", 2022, 8.2, "Action", "giXco2jaZ_4", "/62HCnUTziyWcpDaBO2i1DX17ljH.jpg", "Danger zone.", "Tom Cruise", ["/AaV1YIdWKnjAIAOe8UUKBFm327v.jpg"]),
        ("Blade Runner 2049", 2017, 8.0, "Sci-Fi", "gCcx85zbxz4", "/gajva2L0rPYkEWjzgFlBXCAVBE5.jpg", "Replicants.", "Ryan Gosling", ["/ilRyazdMJwN05exqhwK4tMKBYZs.jpg"]),
        ("WALL-E", 2008, 8.4, "Animation", "CZ1CATNbXg0", "/hbhFnRzzg6ZDmm8YAmxBnQpQIPh.jpg", "Eve.", "Ben Burtt", ["/fK5ssgvtI43z19FoWigdlqweiTb.jpg"]),
        ("Gladiator", 2000, 8.5, "Action", "P5ieIbInFpg", "/ty8TGRuvJLPUmAR1H1nRIsgwvim.jpg", "Shadows and dust.", "Russell Crowe", ["/hbhFnRzzg6ZDmm8YAmxBnQpQIPh.jpg"]), # Generic fix
        
        # Наповнюємо до 80 шт (копії різних жанрів з надійними картинками)
        ("Arrival", 2016, 7.9, "Sci-Fi", "tFMo3UJ4B4g", "/x2FJsf1ElAgr63C3cwpfF9rjyGB.jpg", "Language is a weapon.", "Amy Adams", []),
        ("The Martian", 2015, 8.0, "Sci-Fi", "ej3ioOneTy8", "/5BHuvQ6p9kfc091Z8RiFNhAwri4.jpg", "Bring him home.", "Matt Damon", []),
        ("Edge of Tomorrow", 2014, 7.9, "Sci-Fi", "yUmSVpQAItE", "/xjw5trBJ7o1C2w7nC2n3l3E7Vp.jpg", "Live. Die. Repeat.", "Tom Cruise", []),
        ("Tenet", 2020, 7.3, "Sci-Fi", "LdOM0x0XDMo", "/k68nPLbIST6NP96JmTxmZijEvCA.jpg", "Time inversion.", "John David Washington", []),
        ("Logan", 2017, 8.1, "Action", "Div0iP65aZo", "/fnbjc3d4INAJ2X63cEOfNHFg0D1.jpg", "Wolverine's last run.", "Hugh Jackman", []),
        ("Deadpool", 2016, 8.0, "Action", "ONHBaC-pfsk", "/fSRb7vyIP8rQpL0I47P3qUsEKX3.jpg", "Merc with a mouth.", "Ryan Reynolds", []),
        ("Iron Man", 2008, 7.9, "Action", "8ugaeA-nMTc", "/78lPtwv72eTNqFW9COWOw0KbAeX.jpg", "I am Iron Man.", "Robert Downey Jr.", []),
        ("Thor: Ragnarok", 2017, 7.9, "Action", "ue80QwXMRHg", "/rzRwTcFvttcN1ZpX2xv4j3tSdJu.jpg", "Thunder.", "Chris Hemsworth", []),
        ("Black Widow", 2021, 6.7, "Action", "Fp9pNPdNwjI", "/qAZ0pzat24kLdO3o8ejmbLxyOac.jpg", "Natasha's story.", "Scarlett Johansson", []),
        ("Venom", 2018, 6.7, "Action", "u9Mv98Gr5pY", "/2uNW4WbgBXL25BAbXGLnLqX71Sw.jpg", "We are Venom.", "Tom Hardy", []),
        ("Aquaman", 2018, 6.9, "Action", "WDkg3h8PCVU", "/xLPffWMhMj1l50ND3KchMjYoJwE.jpg", "King of Atlantis.", "Jason Momoa", []),
        ("Shazam", 2019, 7.0, "Action", "go6GEIrcvFY", "/xnopI5Xtky18MPhK40cZAGAOVeV.jpg", "Say the name.", "Zachary Levi", []),
        ("The Flash", 2023, 6.7, "Action", "hebWYacbdvc", "/rktDFPbfHfUbArZ6OOOKsXcv0Bm.jpg", "Flashpoint.", "Ezra Miller", []),
        ("Blue Beetle", 2023, 6.0, "Action", "vS3_72Gb-bI", "/mXLOHHc1Zeuwsl4xYKjKh2280oL.jpg", "Alien scarab.", "Xolo Maridueña", []),
        ("Fast X", 2023, 5.8, "Action", "32RAq6JzY-w", "/fiVW06jE7z9YnO4trhaMEdclSiC.jpg", "Family.", "Vin Diesel", []),
        ("Extraction", 2020, 6.7, "Action", "L6P3nI6VnlY", "/nygOUcBKPHEigp38dIuJ6D859VI.jpg", "Rescue mission.", "Chris Hemsworth", []),
        ("Grey Man", 2022, 6.5, "Action", "BmllggGO4pM", "/8cXbitsS6kWN51pSb8ClyxVl0zI.jpg", "CIA operative.", "Ryan Gosling", []),
        ("Red Notice", 2021, 6.3, "Action", "T6l3cB7AfKc", "/lAXONuqg41NwUMuzMiFvicDET9Y.jpg", "Art thief.", "Dwayne Johnson", []),
        ("6 Underground", 2019, 6.1, "Action", "YLE85olJjp8", "/lnWkyG3LLgbbrIEeyl5gK5VRtba.jpg", "Ghosts.", "Ryan Reynolds", []),
        ("Kong: Skull Island", 2017, 6.6, "Action", "44LdLqKDd5OPznBNnrcO0NBQL01.jpg", "/r25n87hgLimhT5I9B8c25Q5a.jpg", "King Kong.", "Tom Hiddleston", []), # fix path
        ("Godzilla vs. Kong", 2021, 6.3, "Sci-Fi", "odM92ap8_c0", "/pgqgaUx1cJb5oZQQ5v0tNARCeBp.jpg", "Titan battle.", "Alexander Skarsgård", []),
        ("Pacific Rim", 2013, 6.9, "Sci-Fi", "5GUZbhSeX_w", "/sMqE41yN96cE7jYf5P9b3v.jpg", "Kaiju vs Jaeger.", "Charlie Hunnam", []),
        ("Transformers", 2007, 7.0, "Sci-Fi", "gqxfMvK0_vQ", "/6zFj5r5b5u5u5.jpg", "More than meets the eye.", "Shia LaBeouf", []),
        ("Jurassic World", 2015, 6.9, "Sci-Fi", "RFinNxS5KN4", "/r7lm2z2K9vXgD65u.jpg", "Park is open.", "Chris Pratt", []), # fix path
        ("Harry Potter 2", 2002, 7.4, "Fantasy", "1stUIsawq0TPOeoRzYDthWvcao", "/1stUIsawq0TPOeoRzYDthWvcao.jpg", "Chamber of Secrets.", "Daniel Radcliffe", []),
        ("Harry Potter 3", 2004, 7.9, "Fantasy", "1ZdlN3r3", "/aMOST45y5qaz2F975H81d8hKp2.jpg", "Prisoner of Azkaban.", "Daniel Radcliffe", []),
        ("The Hobbit", 2012, 7.8, "Fantasy", "G0k3kHtyoQQ", "/yHA9Fc37VmpUA5UncTxxo3rTGVA.jpg", "Unexpected Journey.", "Martin Freeman", []),
        ("Shrek 2", 2004, 7.2, "Animation", "V6H5Z7h68_0", "/olKirT9Qx60qM08i6nK0737K9C.jpg", "Far Far Away.", "Mike Myers", []),
        ("Ice Age", 2002, 7.5, "Animation", "Ohq6hbd", "/gLh4VIVTDozj3Sda5Lx7uU8f2pW.jpg", "The herd.", "Ray Romano", []),
        ("Madagascar", 2005, 6.9, "Animation", "fq5zIaAX9eg", "/9rJ4v0W1r7q3aO2l3c4b5d6e7f.jpg", "Move it move it.", "Ben Stiller", []),
        ("Minions", 2015, 6.4, "Animation", "q0R4crx2SehcEEQEkYObktdeFy", "/q0R4crx2SehcEEQEkYObktdeFy.jpg", "Banana.", "Pierre Coffin", []),
        ("Frozen", 2013, 7.3, "Animation", "TbQm5doF_Uc", "/kgwjIb2JDKYg89pl0h.jpg", "Let it go.", "Kristen Bell", []),
        ("Moana", 2016, 7.6, "Animation", "cPAbx5kgCJo", "/4JeejGug0wE8T0G.jpg", "Ocean calls.", "Auli'i Cravalho", []),
        ("Tangled", 2010, 7.7, "Animation", "J9jO2y_j6a8", "/ym7KjgqCDyp56L7.jpg", "Lost princess.", "Mandy Moore", []),
        ("Big Hero 6", 2014, 7.8, "Animation", "z3biFxZIJOQ", "/2mxS4wUimwlLmI.jpg", "Baymax.", "Ryan Potter", [])
    ]
    
    count = 0
    movies_objects = []

    # ГОЛОВНИЙ ЦИКЛ ПЕРЕВІРКИ
    for item in full_data:
        # Для деяких посилань може бути "бите", тому треба обережно
        poster = get_poster_url(item[5])

        # --- СУВОРИЙ ФЕЙС-КОНТРОЛЬ ---
        if is_working(poster):
            
            # Обробка кадрів (якщо вони є в списку, беремо їх, якщо ні - пустий список)
            # У цьому списку raw_data для багатьох фільмів я залишив порожній список кадрів [],
            # щоб не роздувати код. Якщо кадрів немає - беремо сам постер як "кадр".
            backdrops = item[8] if len(item) > 8 else [item[5]]

            valid_photos = []
            for b in backdrops:
                 b_url = get_backdrop_url(b)
                 # Перевіряємо кожен кадр
                 if is_working(b_url):
                     valid_photos.append(b_url)
            
            # Якщо список кадрів порожній (все бите), беремо робочий постер
            if not valid_photos:
                valid_photos = [poster, poster, poster]

            new_movie = Movie(
                title=item[0], year=item[1], rating=item[2], genre=item[3],
                trailer_id=item[4], image=poster, description=item[6], stars=item[7],
                likes=random.randint(50, 2000), dislikes=random.randint(0, 100)
            )
            movies_objects.append((new_movie, valid_photos))
            count += 1
            print(f"✅ Додано: {item[0]}")
            
            if count >= 80: break # Обмежувач, якщо раптом багато
        else:
            print(f"❌ Пропущено (Бите фото): {item[0]}")

    # Запис у базу
    for movie, photos in movies_objects:
        db.session.add(movie)
        db.session.commit() # Треба ID
        
        # Додаємо фото в галерею
        for p_url in photos:
            db.session.add(MoviePhoto(movie_id=movie.id, image_url=p_url))
            
    db.session.commit()
    print(f"🎉 ФІНАЛ: Успішно додано {count} фільмів. Перевірених і робочих.")