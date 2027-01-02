"""Tiny translation layer — the whole UI speaks English and Russian.

Usage::

    from botyaraplane.i18n import t, set_language
    set_language("ru")
    t("menu.play")              -> "ИГРАТЬ"
    t("hud.best", value=12)     -> "РЕКОРД 12"
"""

from __future__ import annotations

LANGUAGES = ("en", "ru")
LANGUAGE_NAMES = {"en": "ENGLISH", "ru": "РУССКИЙ"}

_current = "en"

STRINGS: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- main menu
    "menu.play": {"en": "PLAY", "ru": "ИГРАТЬ"},
    "menu.hangar": {"en": "HANGAR", "ru": "АНГАР"},
    "menu.settings": {"en": "SETTINGS", "ru": "НАСТРОЙКИ"},
    "menu.scores": {"en": "RECORDS", "ru": "РЕКОРДЫ"},
    "menu.achievements": {"en": "AWARDS", "ru": "НАГРАДЫ"},
    "menu.howto": {"en": "HOW TO FLY", "ru": "КАК ЛЕТАТЬ"},
    "menu.quit": {"en": "QUIT", "ru": "ВЫХОД"},
    "menu.tagline": {"en": "a tiny plane, a lot of rocks", "ru": "маленький самолёт, много скал"},
    # ---------------------------------------------------------------- common
    "common.back": {"en": "BACK", "ru": "НАЗАД"},
    "common.yes": {"en": "YES", "ru": "ДА"},
    "common.no": {"en": "NO", "ru": "НЕТ"},
    "common.on": {"en": "ON", "ru": "ВКЛ"},
    "common.off": {"en": "OFF", "ru": "ВЫКЛ"},
    "common.best": {"en": "BEST", "ru": "РЕКОРД"},
    "common.score": {"en": "SCORE", "ru": "СЧЁТ"},
    "common.stars": {"en": "STARS", "ru": "ЗВЁЗДЫ"},
    "common.locked": {"en": "LOCKED", "ru": "ЗАКРЫТ"},
    "common.total": {"en": "TOTAL", "ru": "ВСЕГО"},
    "common.empty": {"en": "— nothing here yet —", "ru": "— тут пока пусто —"},
    "common.page": {"en": "PAGE", "ru": "СТР."},
    # ---------------------------------------------------------------- gameplay
    "play.get_ready": {"en": "GET READY", "ru": "ПРИГОТОВЬСЯ"},
    "play.tap": {"en": "CLICK OR SPACE TO FLY", "ru": "КЛИК ИЛИ ПРОБЕЛ — ВЗЛЁТ"},
    "play.perfect": {"en": "PERFECT!", "ru": "ИДЕАЛЬНО!"},
    "play.excellent": {"en": "EXCELLENT!", "ru": "ОТЛИЧНО!"},
    "play.brilliant": {"en": "BRILLIANT!", "ru": "БЛЕСТЯЩЕ!"},
    "play.new_best": {"en": "NEW RECORD!", "ru": "НОВЫЙ РЕКОРД!"},
    "play.shield_saved": {"en": "SHIELD SAVED YOU", "ru": "ЩИТ СПАС ТЕБЯ"},
    "play.game_over": {"en": "GAME OVER", "ru": "ИГРА ОКОНЧЕНА"},
    "play.flying": {"en": "FLYING", "ru": "ПОЛЁТ"},
    "play.retry": {"en": "RETRY", "ru": "ЕЩЁ РАЗ"},
    "play.resume": {"en": "RESUME", "ru": "ПРОДОЛЖИТЬ"},
    "play.restart": {"en": "RESTART", "ru": "ЗАНОВО"},
    "play.to_menu": {"en": "MAIN MENU", "ru": "В МЕНЮ"},
    "play.paused": {"en": "PAUSED", "ru": "ПАУЗА"},
    "play.distance": {"en": "DISTANCE", "ru": "ДИСТАНЦИЯ"},
    "play.medal": {"en": "MEDAL", "ru": "МЕДАЛЬ"},
    "play.no_medal": {"en": "no medal yet", "ru": "медали пока нет"},
    "play.biome": {"en": "BIOME", "ru": "БИОМ"},
    "play.f_distance": {"en": "DISTANCE", "ru": "ДИСТАНЦИЯ"},
    "play.f_perfect": {"en": "PERFECT", "ru": "ИДЕАЛЬНО"},
    "play.f_time": {"en": "TIME", "ru": "ВРЕМЯ"},
    "play.f_biomes": {"en": "BIOMES", "ru": "БИОМЫ"},
    # ---------------------------------------------------------------- power-ups
    "power.shield": {"en": "SHIELD", "ru": "ЩИТ"},
    "power.slowmo": {"en": "SLOW-MO", "ru": "ЗАМЕДЛЕНИЕ"},
    "power.magnet": {"en": "MAGNET", "ru": "МАГНИТ"},
    # ---------------------------------------------------------------- biomes
    "biome.grass": {"en": "GREEN HILLS", "ru": "ЗЕЛЁНЫЕ ХОЛМЫ"},
    "biome.dirt": {"en": "DUSTY CANYON", "ru": "ПЫЛЬНЫЙ КАНЬОН"},
    "biome.snow": {"en": "SNOW FIELDS", "ru": "СНЕЖНЫЕ ПОЛЯ"},
    "biome.ice": {"en": "ICE PEAKS", "ru": "ЛЕДЯНЫЕ ПИКИ"},
    "biome.rock": {"en": "GREY ROCKS", "ru": "СЕРЫЕ СКАЛЫ"},
    # ---------------------------------------------------------------- hangar
    "hangar.title": {"en": "HANGAR", "ru": "АНГАР"},
    "hangar.equipped": {"en": "IN THE AIR", "ru": "В ВОЗДУХЕ"},
    "hangar.equip": {"en": "FLY THIS ONE", "ru": "ВЗЯТЬ ЭТОТ"},
    "hangar.buy": {"en": "BUY", "ru": "КУПИТЬ"},
    "hangar.need_stars": {"en": "NEED {n} MORE", "ru": "НУЖНО ЕЩЁ {n}"},
    "hangar.bought": {"en": "UNLOCKED!", "ru": "ОТКРЫТ!"},
    "hangar.owned": {"en": "OWNED", "ru": "КУПЛЕН"},
    "hangar.plane.blue": {"en": "SKY CADET", "ru": "НЕБЕСНЫЙ КУРСАНТ"},
    "hangar.plane.green": {"en": "FIELD HOPPER", "ru": "ПОЛЕВОЙ КУЗНЕЧИК"},
    "hangar.plane.red": {"en": "RED BARON", "ru": "КРАСНЫЙ БАРОН"},
    "hangar.plane.yellow": {"en": "GOLDEN BEE", "ru": "ЗОЛОТАЯ ПЧЕЛА"},
    "hangar.desc.blue": {"en": "Reliable trainer. Never complains.", "ru": "Надёжная парта. Никогда не ноет."},
    "hangar.desc.green": {"en": "Smells faintly of fresh grass.", "ru": "Слегка пахнет свежей травой."},
    "hangar.desc.red": {"en": "Fast, loud, slightly dramatic.", "ru": "Быстрый, громкий, чуть драматичный."},
    "hangar.desc.yellow": {"en": "Pure gold. Rocks fear it.", "ru": "Чистое золото. Скалы боятся."},
    # ---------------------------------------------------------------- settings
    "settings.title": {"en": "SETTINGS", "ru": "НАСТРОЙКИ"},
    "settings.language": {"en": "LANGUAGE", "ru": "ЯЗЫК"},
    "settings.difficulty": {"en": "DIFFICULTY", "ru": "СЛОЖНОСТЬ"},
    "settings.master": {"en": "MASTER VOLUME", "ru": "ОБЩАЯ ГРОМКОСТЬ"},
    "settings.music": {"en": "MUSIC", "ru": "МУЗЫКА"},
    "settings.sfx": {"en": "SOUND FX", "ru": "ЗВУКИ"},
    "audio.muted": {"en": "MUTE", "ru": "БЕЗ ЗВУКА"},
    "audio.unmuted": {"en": "SOUND ON", "ru": "ЗВУК ВКЛЮЧЁН"},
    "settings.scale": {"en": "WINDOW SIZE", "ru": "РАЗМЕР ОКНА"},
    "settings.fullscreen": {"en": "FULLSCREEN", "ru": "ПОЛНЫЙ ЭКРАН"},
    "settings.font": {"en": "PIXEL FONT", "ru": "ПИКСЕЛЬНЫЙ ШРИФТ"},
    "settings.cursor": {"en": "PIXEL CURSOR", "ru": "ПИКСЕЛЬНЫЙ КУРСОР"},
    "settings.shake": {"en": "SCREEN SHAKE", "ru": "ТРЯСКА ЭКРАНА"},
    "settings.flash": {"en": "SCREEN FLASH", "ru": "ВСПЫШКИ ЭКРАНА"},
    "settings.particles": {"en": "PARTICLES", "ru": "ЧАСТИЦЫ"},
    "settings.fps": {"en": "SHOW FPS", "ru": "ПОКАЗАТЬ FPS"},
    "settings.mode": {"en": "GAME MODE", "ru": "РЕЖИМ ИГРЫ"},
    "settings.fit_window": {"en": "FIT TO DESKTOP", "ru": "ПО РАЗМЕРУ РАБОЧЕГО СТОЛА"},
    "settings.ghost": {"en": "RECORD GHOST", "ru": "ПРИЗРАК РЕКОРДА"},
    "settings.controls": {"en": "CONTROLS", "ru": "УПРАВЛЕНИЕ"},
    "settings.flap": {"en": "FLAP KEY", "ru": "КЛАВИША ВЗМАХА"},
    "settings.pause": {"en": "PAUSE KEY", "ru": "КЛАВИША ПАУЗЫ"},
    "settings.mute": {"en": "MUTE KEY", "ru": "КЛАВИША ЗВУКА"},
    "settings.key_hint": {"en": "CLICK A KEY, THEN PRESS A NEW ONE · ESC CANCELS", "ru": "НАЖМИТЕ КЛАВИШУ, ЗАТЕМ НОВУЮ · ESC ОТМЕНА"},
    "settings.reset_keys": {"en": "RESET KEYS", "ru": "СБРОСИТЬ КЛАВИШИ"},
    "settings.press_key": {"en": "PRESS A KEY…", "ru": "НАЖМИТЕ КЛАВИШУ…"},
    "mode.classic": {"en": "CLASSIC", "ru": "КЛАССИКА"},
    "mode.daily": {"en": "DAILY SEED", "ru": "ЕЖЕДНЕВНЫЙ СИД"},
    "mode.purist": {"en": "PURIST · NO BONUSES", "ru": "ПУРИСТ · БЕЗ БОНУСОВ"},
    "settings.custom_size": {"en": "CUSTOM", "ru": "СВОЙ"},
    "settings.reset": {"en": "RESET PROGRESS", "ru": "СБРОСИТЬ ПРОГРЕСС"},
    "settings.reset_q": {"en": "DELETE ALL PROGRESS?", "ru": "УДАЛИТЬ ВЕСЬ ПРОГРЕСС?"},
    "settings.reset_done": {"en": "progress wiped", "ru": "прогресс стёрт"},
    "settings.hint": {"en": "TAB: TABS  ·  ARROWS / WHEEL: VALUES", "ru": "TAB: ВКЛАДКИ  ·  СТРЕЛКИ / КОЛЕСО: ЗНАЧЕНИЯ"},
    "difficulty.easy": {"en": "EASY", "ru": "ЛЁГКАЯ"},
    "difficulty.normal": {"en": "NORMAL", "ru": "ОБЫЧНАЯ"},
    "difficulty.hard": {"en": "HARD", "ru": "ТЯЖЁЛАЯ"},
    "particles.low": {"en": "LOW", "ru": "МАЛО"},
    "particles.normal": {"en": "NORMAL", "ru": "СРЕДНЕ"},
    "particles.high": {"en": "HIGH", "ru": "МНОГО"},
    # ---------------------------------------------------------------- records
    "scores.title": {"en": "RECORDS", "ru": "РЕКОРДЫ"},
    "scores.rank": {"en": "#", "ru": "#"},
    "scores.date": {"en": "DATE", "ru": "ДАТА"},
    "scores.mode": {"en": "MODE", "ru": "РЕЖИМ"},
    "scores.stats": {"en": "FLIGHT LOG", "ru": "ЖУРНАЛ ПОЛЁТОВ"},
    "stats.games": {"en": "FLIGHTS", "ru": "ПОЛЁТОВ"},
    "stats.score": {"en": "POINTS TOTAL", "ru": "ОЧКОВ ВСЕГО"},
    "stats.stars": {"en": "STARS TOTAL", "ru": "ЗВЁЗД ВСЕГО"},
    "stats.distance": {"en": "DISTANCE", "ru": "ДИСТАНЦИЯ"},
    "stats.playtime": {"en": "TIME IN AIR", "ru": "ВРЕМЯ В ВОЗДУХЕ"},
    "stats.crashes": {"en": "CRASHES", "ru": "КРУШЕНИЙ"},
    "stats.perfect": {"en": "PERFECT PASSES", "ru": "ИДЕАЛЬНЫХ ПРОХОДОВ"},
    # ---------------------------------------------------------------- awards
    "awards.title": {"en": "AWARDS", "ru": "НАГРАДЫ"},
    "awards.progress": {"en": "{done} OF {total} UNLOCKED", "ru": "ОТКРЫТО {done} ИЗ {total}"},
    "awards.unlocked": {"en": "AWARD UNLOCKED", "ru": "НОВАЯ НАГРАДА"},
    # ---------------------------------------------------------------- how to fly
    "howto.title": {"en": "HOW TO FLY", "ru": "КАК ЛЕТАТЬ"},
    "howto.l1": {"en": "SPACE / W / UP / LEFT CLICK — flap the wings", "ru": "ПРОБЕЛ / W / ВВЕРХ / ЛКМ — взмах крыльев"},
    "howto.l2": {"en": "ESC or P — pause the flight", "ru": "ESC или P — пауза полёта"},
    "howto.l3": {"en": "F11 — fullscreen, M — mute everything", "ru": "F11 — полный экран, M — выключить звук"},
    "howto.l4": {"en": "Fly between the rocks. Rocks are not soft.", "ru": "Лети между скал. Скалы не мягкие."},
    "howto.l5": {"en": "Grab stars — they buy new planes in the hangar.", "ru": "Собирай звёзды — на них покупают самолёты."},
    "howto.l6": {"en": "Pass through the middle of a gap for PERFECT +1.", "ru": "Пролетай по центру щели: ИДЕАЛЬНО +1."},
    "howto.l7": {"en": "Shield eats one crash, hourglass slows the world,", "ru": "Щит съедает одно крушение, часы замедляют мир,"},
    "howto.l8": {"en": "the magnet pulls every star towards you.", "ru": "магнит притягивает к тебе все звёзды."},
    "howto.l9": {"en": "The biome changes every 8 rocks. Good luck, pilot!", "ru": "Биом меняется каждые 8 скал. Удачи, пилот!"},
    "howto.credits": {"en": "art & audio: Kenney (CC0) · fonts: Pixeloid, Departure Mono, monogram, Born2bSporty", "ru": "графика и звук: Kenney (CC0) · шрифты: Pixeloid, Departure Mono, monogram, Born2bSporty"},
}

# Achievements get their own block so the list stays readable.
ACHIEVEMENT_STRINGS: dict[str, dict[str, dict[str, str]]] = {
    "first_flight": {
        "name": {"en": "FIRST FLIGHT", "ru": "ПЕРВЫЙ ПОЛЁТ"},
        "desc": {"en": "Take off at least once", "ru": "Взлететь хотя бы раз"},
    },
    "score_10": {
        "name": {"en": "ROOKIE PILOT", "ru": "НОВИЧОК"},
        "desc": {"en": "Score 10 points in one run", "ru": "Набрать 10 очков за полёт"},
    },
    "score_25": {
        "name": {"en": "SKY VETERAN", "ru": "ВЕТЕРАН НЕБА"},
        "desc": {"en": "Score 25 points in one run", "ru": "Набрать 25 очков за полёт"},
    },
    "score_50": {
        "name": {"en": "LEGEND OF THE AIR", "ru": "ЛЕГЕНДА ВОЗДУХА"},
        "desc": {"en": "Score 50 points in one run", "ru": "Набрать 50 очков за полёт"},
    },
    "stars_100": {
        "name": {"en": "STAR HOARDER", "ru": "ЗВЕЗДОЛОВ"},
        "desc": {"en": "Collect 100 stars in total", "ru": "Собрать 100 звёзд всего"},
    },
    "ten_in_run": {
        "name": {"en": "VACUUM CLEANER", "ru": "ПЫЛЕСОС"},
        "desc": {"en": "Collect 10 stars in one run", "ru": "Собрать 10 звёзд за полёт"},
    },
    "all_planes": {
        "name": {"en": "FULL HANGAR", "ru": "ПОЛНЫЙ АНГАР"},
        "desc": {"en": "Unlock every plane", "ru": "Открыть все самолёты"},
    },
    "perfect_5": {
        "name": {"en": "THREAD THE NEEDLE", "ru": "В ИГОЛЬНОЕ УШКО"},
        "desc": {"en": "5 perfect passes in one run", "ru": "5 идеальных проходов за полёт"},
    },
    "survivor": {
        "name": {"en": "LONG HAUL", "ru": "ДАЛЬНИЙ РЕЙС"},
        "desc": {"en": "Stay airborne for 60 seconds", "ru": "Продержаться в воздухе 60 секунд"},
    },
    "globetrotter": {
        "name": {"en": "GRAND TOUR", "ru": "БОЛЬШОЙ ТУР"},
        "desc": {"en": "Visit all 5 biomes in one run", "ru": "Побывать во всех 5 биомах за полёт"},
    },
    "shieldbreaker": {
        "name": {"en": "BOUNCED OFF", "ru": "ОТСКОЧИЛ"},
        "desc": {"en": "Survive a crash with a shield", "ru": "Пережить крушение со щитом"},
    },
    "hardcore": {
        "name": {"en": "HARDCORE", "ru": "ХАРДКОР"},
        "desc": {"en": "Score 20 points on HARD", "ru": "Набрать 20 очков на ТЯЖЁЛОЙ"},
    },
}


def set_language(lang: str) -> None:
    global _current
    _current = lang if lang in LANGUAGES else "en"


def get_language() -> str:
    return _current


def t(key: str, **kwargs: object) -> str:
    """Translate ``key`` into the active language, formatting ``{placeholders}``."""
    entry = STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(_current) or entry.get("en") or key
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def achievement_text(key: str, field: str) -> str:
    entry = ACHIEVEMENT_STRINGS.get(key, {}).get(field, {})
    return entry.get(_current) or entry.get("en") or key
