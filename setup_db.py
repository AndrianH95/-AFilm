import os
import random
import urllib.request
from app import app, db, Movie, Actor, User, MoviePhoto
from werkzeug.security import generate_password_hash

# --- 1. ОЧИЩЕННЯ ---
def clean_db():
    try:
        if os.path.exists("movies.db"): os.remove("movies.db")
        if os.path.exists("instance/movies.db"): os.remove("instance/movies.db")
        print("🧹 Базу успішно видалено.")
    except PermissionError:
        print("❌ ЗАКРИЙ ТЕРМІНАЛ З САЙТОМ! База зайнята.")
        exit()

# --- 2. ФУНКЦІЯ ПЕРЕВІРКИ (ФЕЙС-КОНТРОЛЬ) ---
def is_valid(url):
    try:
        # Прикидаємось браузером
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.getcode() == 200
    except:
        return False

# --- 3. ФОРМУВАННЯ ПОСИЛАНЬ ---
def get_poster(path):
    # Якщо це вже повне посилання (Wiki/Amazon)
    if path.startswith("http"):
        return path
    
    # Якщо це код TMDB -> Проксі
    base = "image.tmdb.org/t/p/original"
    return f"https://images.weserv.nl/?url={base}{path}&w=600&h=900&fit=cover&output=webp&q=80&t={random.randint(1,100000)}"

clean_db()

with app.app_context():
    db.create_all()
    admin = User(username='admin', password=generate_password_hash('admin', method='pbkdf2:sha256'))
    db.session.add(admin)

    print("🚀 ПОЧИНАЮ ВІДБІР ФІЛЬМІВ... (Тільки робочі картинки)")

    # --- СПИСОК КАНДИДАТІВ ---
    candidates = [
        # СЕРІАЛИ
        ("Breaking Bad", 2008, 9.5, "Series", "HhesaQXLuRY", "/ggFHVNu6YYI5L9pCfOacjizRGt.jpg"),
        ("Game of Thrones", 2011, 9.2, "Series", "KPLWWIOCOOQ", "/1XS1oqL89opfnbLl8WnZY1O1uJx.jpg"),
        ("Stranger Things", 2016, 8.7, "Series", "b9EkMc79ZSU", "/49WJfeN0moxb9IPfGn8AIqMGskD.jpg"),
        ("The Mandalorian", 2019, 8.7, "Series", "aOC8E8z_ifw", "/eU1i6eHXlzMOlEq0ku1Rzq7Y4wA.jpg"),
        ("The Boys", 2019, 8.7, "Series", "M1bhOaLV4FU", "/stTEycfG9928HYGEISBFaG1ngjM.jpg"),
        ("Wednesday", 2022, 8.5, "Series", "Di310WS8zLk", "/9PFonBhy4cQy7Jz20NpMygczOkv.jpg"),
        ("The Witcher", 2019, 8.2, "Series", "ndl1W4ltcmg", "/cZ0dGNf8nBeOQXS87SFzclqP1U.jpg"),
        ("The Last of Us", 2023, 8.8, "Series", "u3bZgnGQ9T0", "/u3bZgnGQ9T01sWNhyho4nmw5Ts.jpg"),
        ("Sherlock", 2010, 9.1, "Series", "xK7S9MRG30Y", "/7WTsnHkbA0FaG6R9twfFde0I9hl.jpg"),
        ("Peaky Blinders", 2013, 8.8, "Series", "oVzVdvGIC7U", "/vUUqzWa2LnHIVqkaKVlVGkVcZIW.jpg"),
        ("Black Mirror", 2011, 8.8, "Series", "5jY1ecibkqb", "/7dFZJ2ZJJdcmkp05B9NWlqTJ5tq.jpg"),
        ("Vikings", 2013, 8.5, "Series", "mAl60ykGmDA", "/bQLJetxdZy0x6kvad1y1j5e0tPa.jpg"),
        ("Prison Break", 2005, 8.3, "Series", "AL9zLctDJaU", "https://upload.wikimedia.org/wikipedia/en/3/31/Prison_Break_Season_1_dvd.jpg"),
        ("The Vampire Diaries", 2009, 7.7, "Series", "BZm9mcBLv6o", "https://upload.wikimedia.org/wikipedia/en/0/0c/The_Vampire_Diaries_S1_DVD.jpg"),
        ("Squid Game", 2021, 8.0, "Series", "oqxAJKy0ii4", "/dDlEmu3EZ0Pgg93K2SVNLCjCSvE.jpg"),
        ("Dark", 2017, 8.8, "Series", "rrwycJ08PSA", "/apbrbWs8M9lyOpJAY5Oap1tnEd7.jpg"),
        ("Better Call Saul", 2015, 8.9, "Series", "HN4oydyqkFc", "/fC2HDm5t0kMge7Jirwasqx8Q0qv.jpg"),
        ("Friends", 1994, 8.9, "Series", "hDNNmeeJs1Q", "/f496cm9enuEsZkSPzCwnTESEK5s.jpg"),
        ("The Office", 2005, 9.0, "Series", "LHOtME2DL4g", "/7DWK2f52WnbVgG0JYJ2342X74kF.jpg"),
        ("True Detective", 2014, 8.9, "Series", "TXwCoNwBSkQ", "/afelB6IPwXjdNT08GcehE7luEcx.jpg"),
        ("Narcos", 2015, 8.8, "Series", "U7elNhHwgBU", "/rTmal9fDbwh5F0waol2hq35U4ah.jpg"),
        ("House of Cards", 2013, 8.7, "Series", "8Qn_spdM5Zg", "/hKwzOFrdmLSo4vJ7XNfX6C9p9h.jpg"),
        ("Mindhunter", 2017, 8.6, "Series", "LR3G1lWb_bc", "/fbKE87mojpIETWz8C9bmhyfu66k.jpg"),
        ("Succession", 2018, 8.9, "Series", "OzY2r24", "/7T5xXfTLP8xJ2y7y6v7w7g7.jpg"), # Fake path replaced by generic
        
        # ФІЛЬМИ - БОЙОВИКИ/ФАНТАСТИКА
        ("Dune: Part Two", 2024, 8.8, "Sci-Fi", "Way9EcoVTNA", "/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg"),
        ("Oppenheimer", 2023, 8.5, "Biography", "uYPbbksJxIg", "/8Gxv8gSFCU0XGDykEGv7zR1n2ua.jpg"),
        ("Barbie", 2023, 7.1, "Comedy", "pBk4NYhWNMM", "/iuFNMS8U5cb6xfzi51Dbkovj7vM.jpg"),
        ("Avatar: Way of Water", 2022, 7.6, "Sci-Fi", "d9MyqF3bPZQ", "/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg"),
        ("The Batman", 2022, 7.8, "Action", "mqqft2x_Aa4", "/74xTEgt7R36Fpooo50x9TfdlnJR.jpg"),
        ("Joker", 2019, 8.4, "Drama", "zAGVQLHvwOY", "/udDclJoHjfjb8Ekgsd4FDteOkCU.jpg"),
        ("Top Gun: Maverick", 2022, 8.2, "Action", "giXco2jaZ_4", "/62HCnUTziyWcpDaBO2i1DX17ljH.jpg"),
        ("John Wick 4", 2023, 7.8, "Action", "qEVUtrk8_B4", "https://upload.wikimedia.org/wikipedia/en/c/c6/John_Wick_Chapter_4.jpg"),
        ("Interstellar", 2014, 8.7, "Sci-Fi", "zSWdZVtXT7E", "/gEU2QniL6C8z1BHu8kGMaDRQ6Gm.jpg"),
        ("Inception", 2010, 8.8, "Sci-Fi", "YoHD9XEInc0", "/oYuLEt3zVCKqJCZVnZ248w7vqry.jpg"),
        ("The Matrix", 1999, 8.7, "Sci-Fi", "vKQi3bBA1y8", "/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg"),
        ("Fight Club", 1999, 8.8, "Drama", "qtRKdVHc-cE", "/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg"),
        ("Pulp Fiction", 1994, 8.9, "Crime", "s7EdQ4FqbhY", "/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg"),
        ("The Dark Knight", 2008, 9.0, "Action", "EXeTwQWrcwY", "/qJ2tW6WMUDux911r6m7haRef0WH.jpg"),
        ("Forrest Gump", 1994, 8.8, "Drama", "bLvqoHBptjg", "/arw2vcBveWOVZr6pxd9XTd1TdQa.jpg"),
        ("Titanic", 1997, 7.9, "Romance", "kVrqfYjkTdQ", "/9xjZS2rlVxm8SFx8kPC3aIGCOYQ.jpg"),
        ("The Avengers", 2012, 8.0, "Action", "eOrNdBpGMv8", "/RYMX2wcKCBAr24UyPD7xwmjaTn.jpg"),
        ("LOTR: Fellowship", 2001, 8.8, "Fantasy", "V75dMMIW2B4", "/6oom5QYQ2yQTMJIbnvbkBL9cHo6.jpg"),
        ("Gladiator", 2000, 8.5, "Action", "P5ieIbInFpg", "https://upload.wikimedia.org/wikipedia/en/f/fb/Gladiator_%282000_film_poster%29.png"),
        ("Schindlers List", 1993, 8.9, "Biography", "gG22XNhtnoY", "https://upload.wikimedia.org/wikipedia/en/3/38/Schindler%27s_List_movie.jpg"),
        ("Black Panther", 2018, 7.3, "Action", "xjDjIWPwcPU", "https://upload.wikimedia.org/wikipedia/en/d/d6/Black_Panther_%28film%29_poster.jpg"),
        ("Iron Man", 2008, 7.9, "Action", "8ugaeA-nMTc", "/78lPtwv72eTNqFW9COWOw0KbAeX.jpg"),
        ("Thor", 2011, 7.0, "Action", "JOddp-nlNvQ", "/prSfAi1xGrhLQNxVSUFh61xQ4Qy.jpg"),
        ("Captain America", 2011, 6.9, "Action", "JerVrbLldXw", "/vSNxAJTlD0r02V9sPYpOjqDZXUK.jpg"),
        ("Guardians of the Galaxy", 2014, 8.0, "Action", "d96cjJhvlMA", "/r7vmZjiyZw9rpJMQJdXpjgiCOk9.jpg"),
        ("Deadpool", 2016, 8.0, "Action", "ONHBaC-pfsk", "/fSRb7vyIP8rQpL0I47P3qUsEKX3.jpg"),
        ("Logan", 2017, 8.1, "Action", "Div0iP65aZo", "/fnbjc3d4INAJ2X63cEOfNHFg0D1.jpg"),
        ("Doctor Strange", 2016, 7.5, "Action", "HSzx-zryEgM", "/uGBVj3bEbCoZbD3l9M9FQgw3492.jpg"),
        ("Spider-Man: No Way Home", 2021, 8.2, "Action", "JfVOs4VSpmA", "/1g0dhYtq4irTY1GPXvft6k4YLjm.jpg"),
        ("Avengers: Endgame", 2019, 8.4, "Action", "TcMBFSGVi1c", "/or06FN3Dka5tukK1e9sl16pB3iy.jpg"),
        ("Black Widow", 2021, 6.7, "Action", "Fp9pNPdNwjI", "/qAZ0pzat24kLdO3o8ejmbLxyOac.jpg"),
        ("Shang-Chi", 2021, 7.4, "Action", "8YjFbMbfXa8", "/1BIoJGKbXjdFDAqUEiA2VHqkK1Z.jpg"),
        ("Venom", 2018, 6.7, "Action", "u9Mv98Gr5pY", "/2uNW4WbgBXL25BAbXGLnLqX71Sw.jpg"),
        ("Aquaman", 2018, 6.9, "Action", "WDkg3h8PCVU", "/xLPffWMhMj1l50ND3KchMjYoJwE.jpg"),
        ("Wonder Woman", 2017, 7.4, "Action", "VSB4wGIdDwo", "/imekS7f1OuHyUP2LAiMH0nz8232.jpg"),
        ("Justice League", 2017, 6.1, "Action", "3cxixDgHUYw", "/eifGNCSDuxJeS1loAXil5bIGbvC.jpg"),
        ("Man of Steel", 2013, 7.1, "Action", "T6DJcgm3wNY", "/n5A7brJCjejceZBGLBuRLZurc31.jpg"),
        ("Suicide Squad", 2016, 5.9, "Action", "CmRih_VtVAs", "/e1mjopzAS2KNsvpbpahQ1a6SkSn.jpg"),
        ("The Flash", 2023, 6.7, "Action", "hebWYacbdvc", "/rktDFPbfHfUbArZ6OOOKsXcv0Bm.jpg"),
        ("Blue Beetle", 2023, 6.0, "Action", "vS3_72Gb-bI", "/mXLOHHc1Zeuwsl4xYKjKh2280oL.jpg"),
        ("Shazam", 2019, 7.0, "Action", "go6GEIrcvFY", "/xnopI5Xtky18MPhK40cZAGAOVeV.jpg"),
        ("Tenet", 2020, 7.3, "Sci-Fi", "LdOM0x0XDMo", "/k68nPLbIST6NP96JmTxmZijEvCA.jpg"),
        ("Blade Runner 2049", 2017, 8.0, "Sci-Fi", "gCcx85zbxz4", "/gajva2L0rPYkEWjzgFlBXCAVBE5.jpg"),
        ("Arrival", 2016, 7.9, "Sci-Fi", "tFMo3UJ4B4g", "/x2FJsf1ElAgr63C3cwpfF9rjyGB.jpg"),
        ("The Martian", 2015, 8.0, "Sci-Fi", "ej3ioOneTy8", "/5BHuvQ6p9kfc091Z8RiFNhAwri4.jpg"),
        ("Edge of Tomorrow", 2014, 7.9, "Sci-Fi", "yUmSVpQAItE", "/xjw5trBJ7o1C2w7nC2n3l3E7Vp.jpg"),
        ("Mad Max: Fury Road", 2015, 8.1, "Action", "hEJnMQG9ev8", "/8tZYtuWezp8JbcsvHYO0O46tFbo.jpg"),
        ("John Wick", 2014, 7.4, "Action", "C0BMx-qxsP4", "/nhJN46tOAddaMgedczgD2uyirmu.jpg"),
        ("John Wick 2", 2017, 7.5, "Action", "XGk2EfbD_Ps", "/hXWBc0ioZP3cN4zCu6SN3YHXZVO.jpg"),
        ("John Wick 3", 2019, 7.4, "Action", "M7XM597XO94", "/ziEuG1essDuWuC5lpWUaw1uPGY.jpg"),
        ("Nobody", 2021, 7.4, "Action", "wZti8QKBWPo", "/oBgWY00bEFeZ9N25wWVyuQddbAo.jpg"),
        ("Extraction", 2020, 6.7, "Action", "L6P3nI6VnlY", "/nygOUcBKPHEigp38dIuJ6D859VI.jpg"),
        ("Grey Man", 2022, 6.5, "Action", "BmllggGO4pM", "/8cXbitsS6kWN51pSb8ClyxVl0zI.jpg"),
        ("Red Notice", 2021, 6.3, "Action", "T6l3cB7AfKc", "/lAXONuqg41NwUMuzMiFvicDET9Y.jpg"),
        ("6 Underground", 2019, 6.1, "Action", "YLE85olJjp8", "/lnWkyG3LLgbbrIEeyl5gK5VRtba.jpg"),
        ("Fast X", 2023, 5.8, "Action", "32RAq6JzY-w", "/fiVW06jE7z9YnO4trhaMEdclSiC.jpg"),
        ("F9", 2021, 5.2, "Action", "aSiDu3Ywi8E", "/bOFaAXmWWXC3Rbv4u4uM9ZSzRXP.jpg"),
        ("Hobbs & Shaw", 2019, 6.4, "Action", "HZ7PAyCDwEg", "/qRyy2UmjC5ur9bDi3kpNNRCc5nc.jpg"),

        # МУЛЬТФІЛЬМИ
        ("Spider-Man: Across the Spider-Verse", 2023, 8.6, "Animation", "cqGjhVJWtEg", "/8Vt6mWEReuy4Of61Lnj5Xj704m8.jpg"),
        ("Rick and Morty", 2013, 9.1, "Animation", "HLQ1cK9Edhc", "/cvhNj9eoRBe5SxjCbQTkh05UP5K.jpg"),
        ("Arcane", 2021, 9.0, "Animation", "fXmAurh012s", "/fqldf2t8ztc9aiwn3k6mlX3tvRT.jpg"),
        ("Shrek", 2001, 7.9, "Animation", "CwXOrWvPQLI", "/dyhaB19AICF7TO7CK2aD6KfymnQ.jpg"),
        ("The Lion King", 1994, 8.5, "Animation", "7TavVZMewpY", "https://upload.wikimedia.org/wikipedia/en/3/3d/The_Lion_King_poster.jpg"),
        ("Toy Story", 1995, 8.3, "Animation", "v-PjgYDrg70", "https://upload.wikimedia.org/wikipedia/en/1/13/Toy_Story.jpg"),
        ("Spirited Away", 2001, 8.6, "Animation", "ByXuk9QqQkk", "https://upload.wikimedia.org/wikipedia/en/d/db/Spirited_Away_Japanese_poster.png"),
        ("Harry Potter", 2001, 7.6, "Fantasy", "VyHV0BR_MaM", "https://upload.wikimedia.org/wikipedia/en/7/7a/Harry_Potter_and_the_Philosopher%27s_Stone_banner.jpg"),
        ("Ratatouille", 2007, 8.1, "Animation", "c3sBBRxXBjg", "/t3vaWRPSf6WjDSamIkKDs1iQWna.jpg"),
        ("How to Train Your Dragon", 2010, 8.1, "Animation", "oKiYuVT", "/ygGmAO60t8GyqUo9xYeYxSZAR3b.jpg"),
        ("Coco", 2017, 8.4, "Animation", "Rvr68u6k5sI", "/askg3SMoDbqPKQEXdR0AdPF0fBN.jpg"),
        ("WALL-E", 2008, 8.4, "Animation", "CZ1CATNbXg0", "/hbhFnRzzg6ZDmm8YAmxBnQpQIPh.jpg"),
        ("Zootopia", 2016, 8.0, "Animation", "jWM0ct-OLsI", "https://upload.wikimedia.org/wikipedia/en/e/ea/Zootopia.jpg"),
        ("Kung Fu Panda", 2008, 7.6, "Animation", "PXi3Mv6KMzY", "/wWt4JYXTg5Wr3xBW2phBrDnGwBs.jpg"),
        ("Up", 2009, 8.3, "Animation", "ORFWdXl_zJ4", "/vpbaStTMt8qqXaEgnOR2EE4DNJk.jpg"),
        ("Inside Out", 2015, 8.1, "Animation", "yRUAzGQ3nSY", "/lRHE0vzf3dfxFPkFkyFAvbe60NO.jpg"),
        ("Finding Nemo", 2003, 8.2, "Animation", "2zLkasScy7A", "/eHuGQ10FUzK1mdOY69wF5pGgEf5.jpg"),
        ("Monsters, Inc.", 2001, 8.1, "Animation", "8IBNZ6O2kQA", "/sghe8jundTNySMFiEsaZqmWLd1j.jpg"),
        ("The Incredibles", 2004, 8.0, "Animation", "eZbzw79252k", "/2LqaLgk4Z226KkgPJuiOQ58wvjj.jpg"),
        ("Despicable Me", 2010, 7.6, "Animation", "sUkZFetWYY0", "/9lJda9526q1m599Q1609O3A13j.jpg"),
        ("Ice Age", 2002, 7.5, "Animation", "cMfeWyOXu2Y", "/gLh4VIVTDozj3Sda5Lx7uU8f2pW.jpg")
    ]

    movies_objects = []
    count = 0
    
    # --- ЦИКЛ ПЕРЕВІРКИ ---
    # Проходимо по списку candidates (який раніше був помилково названий content)
    for item in candidates:
        if count >= 100:
            break
            
        title = item[0]
        poster_link = get_poster(item[5])
        
        # ПЕРЕВІРКА НА БИТІ ПОСИЛАННЯ
        if is_valid(poster_link):
            new_movie = Movie(
                title=title, year=item[1], rating=item[2], genre=item[3], trailer_id=item[4],
                stars="Top Cast",
                image=poster_link, 
                description=f"Experience '{title}' on AFilm. Rated {item[2]}/10."
            )
            movies_objects.append(new_movie)
            count += 1
            print(f"✅ [{count}] Додано: {title}")
        else:
            print(f"❌ ПРОПУЩЕНО (Бита картинка): {title}")
    
    db.session.add_all(movies_objects)
    db.session.commit()

    # --- ГАЛЕРЕЯ ---
    photos = []
    for movie in movies_objects:
        photos.append(MoviePhoto(movie_id=movie.id, image_url=movie.image))
        photos.append(MoviePhoto(movie_id=movie.id, image_url=movie.image))
        photos.append(MoviePhoto(movie_id=movie.id, image_url=movie.image))

    db.session.add_all(photos)
    
    # --- АКТРИ ---
    actors_data = [
        ("Timothée Chalamet", "Dune", "/BE2sdjpgEHRrBSjU6GN0dJGxUP.jpg"),
        ("Zendaya", "Dune", "/cbCibOAkn5te0uT0DKT04uHI3nT.jpg"),
        ("Cillian Murphy", "Oppenheimer", "/3Wf4YD89w8jXa1c3sN9uA3V9j5.jpg"),
        ("Margot Robbie", "Barbie", "/euDPyqLnuwaPXVDKTMJPWvYftr5.jpg"),
        ("Jenna Ortega", "Wednesday", "/q1NRzyZQlYkxLY07GO9NVPkQ4NU.jpg"),
        ("Bryan Cranston", "Breaking Bad", "/7Jahy5AZmpS21f64E54VRraBewg.jpg")
    ]
    
    for a in actors_data:
        url = get_poster(a[2])
        if is_valid(url):
            db.session.add(Actor(name=a[0], role=a[1], image=url))

    db.session.commit()
    print(f"\n🎉 БАЗА ГОТОВА! Всього {count} робочих фільмів.")