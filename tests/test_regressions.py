"""Headless regression checks for gameplay, persistence and UI."""
import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["BOTYARAPLANE_DATA_DIR"] = tempfile.mkdtemp()

import pygame
from botyaraplane import __version__
from botyaraplane.app import App
from botyaraplane.i18n import achievement_text, set_language, t
from botyaraplane.profile import Profile
from botyaraplane.scenes.hangar import HangarScene
from botyaraplane.scenes.menu import MenuScene
from botyaraplane.scenes.pause import PauseScene
from botyaraplane.scenes.records import RecordsScene
from botyaraplane.scenes.settings_scene import SettingsScene
from botyaraplane.scenes.play import PlayScene
from botyaraplane.constants import DIFFICULTIES, SLOWMO_FACTOR, SPEED_RAMP, THEME_EVERY
from botyaraplane.settings import Settings
from botyaraplane.ui import Button, OptionRow, SliderRow, WidgetList
from botyaraplane.world.obstacles import ObstacleField, ROCK_W, RockPair
from botyaraplane.world.particles import ParticleSystem
from botyaraplane.world.themes import theme_at


class Regressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = App()

    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown()

    def setUp(self):
        self.app.settings.difficulty = "normal"
        self.app.settings.mode = "classic"
        self.app.settings.plane = "Blue"
        self.app.settings.muted = False
        self.app.settings.ghost = True
        self.app.settings.screen_flash = True
        self.app.profile = Profile()
        set_language("en")
        self.app.toasts.clear()
        self.app.replace(MenuScene(self.app))

    def test_audio_tab_mouse_up_and_escape(self):
        app = self.app
        app.replace(MenuScene(app))
        scene = SettingsScene(app)
        app.push(scene)
        scene.switch_tab("audio")
        tab = scene.widgets.widgets[2].rect.center
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=tab))
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=tab))
        self.assertEqual(scene.tab, "video")
        scene.switch_tab("audio")
        back = scene.back_button.rect.center
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=back))
        scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=back))
        self.assertIsInstance(app.scene, MenuScene)

    def test_keyboard_tabs_and_escape_from_audio(self):
        app = self.app
        app.replace(MenuScene(app))
        scene = SettingsScene(app)
        app.push(scene)
        scene.switch_tab("audio")
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=0))
        self.assertEqual(scene.tab, "video")
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=pygame.KMOD_SHIFT))
        self.assertEqual(scene.tab, "audio")
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0))
        self.assertIsInstance(app.scene, MenuScene)

    def test_dragging_button_outside_clears_focus(self):
        button = Button(pygame.Rect(10, 10, 100, 40), 'test', lambda app: None)
        widgets = WidgetList([button])
        widgets.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(20, 20), buttons=(0, 0, 0), rel=(1, 1)), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 20)), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(200, 200), buttons=(1, 0, 0), rel=(1, 1)), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(200, 200)), self.app)
        self.assertIsNone(widgets.focused)
        self.assertFalse(button.hovered)

    def test_confirmation_closing_suppresses_hover(self):
        scene = SettingsScene(self.app)
        scene.ask_reset()
        with patch.object(self.app.audio, 'suppress_hover') as suppress:
            scene.cancel_reset()
            suppress.assert_called_once()

    def test_touch_coordinates_are_converted_from_normalized_window_space(self):
        app = self.app
        event = pygame.event.Event(pygame.FINGERDOWN, x=0.5, y=0.5)
        mapped = app._touch_to_mouse(event)
        self.assertEqual(mapped.type, pygame.MOUSEBUTTONDOWN)
        self.assertEqual(mapped.button, 1)
        self.assertEqual(mapped.pos, (int(0.5 * (app.screen.get_width() - 1)),
                                      int(0.5 * (app.screen.get_height() - 1))))

    def test_key_capture_updates_bindings_and_builtin_aliases_remain(self):
        scene = SettingsScene(self.app)
        scene.switch_tab("controls")
        scene.begin_capture("flap")
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=0))
        self.assertEqual(self.app.settings.keybinds["flap"], pygame.K_f)
        self.assertIn(pygame.K_f, self.app.settings.keys_for("flap"))
        self.assertIn(pygame.K_SPACE, self.app.settings.keys_for("flap"))
        scene.begin_capture("pause")
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0))
        self.assertIsNone(scene.capture_action)

    def test_custom_bindings_take_priority_over_global_shortcuts(self):
        settings = self.app.settings
        old_binds = dict(settings.keybinds)
        old_fullscreen = settings.fullscreen
        old_muted = settings.muted
        old_window_size = settings.window_size
        old_fit_window = settings.fit_window
        old_window_scale = settings.window_scale

        def restore_display_settings():
            settings.keybinds = old_binds
            settings.fullscreen = old_fullscreen
            settings.muted = old_muted
            settings.window_size = old_window_size
            settings.fit_window = old_fit_window
            settings.window_scale = old_window_scale
            self.app.apply_display()

        self.addCleanup(restore_display_settings)
        settings.keybinds = dict(Settings().keybinds)
        settings.fullscreen = False
        settings.muted = False
        scene = PlayScene(self.app)
        self.app.push(scene)

        def send(key):
            pygame.event.clear()
            self.app._held_keys.clear()
            self.app._key_down_ticks.clear()
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
            self.app._pump_events()

        settings.bind("flap", pygame.K_m)
        send(pygame.K_m)
        self.assertEqual(scene.state, "playing")
        self.assertFalse(settings.muted)

        settings.bind("pause", pygame.K_F11)
        send(pygame.K_F11)
        self.assertIsInstance(self.app.scene, PauseScene)
        self.assertFalse(settings.fullscreen)

        settings.keybinds = dict(Settings().keybinds)
        settings.bind("mute", pygame.K_F11)
        self.app.replace(MenuScene(self.app))
        send(pygame.K_F11)
        self.assertTrue(settings.muted)
        self.assertFalse(settings.fullscreen)

    def test_daily_seed_is_repeatable_and_purist_disables_bonus_rules(self):
        self.app.settings.mode = "daily"
        first = PlayScene(self.app)
        second = PlayScene(self.app)
        first.field.ensure_ahead()
        second.field.ensure_ahead()
        self.assertEqual([(p.x, p.gap_top, p.gap_h) for p in first.field.pairs],
                         [(p.x, p.gap_top, p.gap_h) for p in second.field.pairs])
        self.assertEqual([(s.x, s.y, s.kind, s.phase) for s in first.field.stars],
                         [(s.x, s.y, s.kind, s.phase) for s in second.field.stars])
        self.assertEqual([(p.x, p.y, p.kind, p.phase) for p in first.field.powerups],
                         [(p.x, p.y, p.kind, p.phase) for p in second.field.powerups])
        self.app.settings.mode = "purist"
        purist = PlayScene(self.app)
        self.assertFalse(purist.field.powerups_enabled)
        self.assertFalse(purist.bonuses_enabled)
        self.assertEqual(purist._register_combo(), (0, 0))

    def test_purist_does_not_change_seeded_field_layout(self):
        config = {**DIFFICULTIES["normal"], "star_chance": 1.0}
        classic = ObstacleField(config, rng=random.Random(123))
        purist = ObstacleField(config, rng=random.Random(123))
        purist.powerups_enabled = False
        with patch("botyaraplane.world.obstacles.POWERUP_CHANCE", 1.0):
            for index in range(8):
                classic.spawn(index * 300)
                purist.spawn(index * 300)
        self.assertEqual(
            [(p.x, p.gap_top, p.gap_h) for p in classic.pairs],
            [(p.x, p.gap_top, p.gap_h) for p in purist.pairs],
        )
        self.assertEqual(
            [(s.x, s.y, s.kind, s.phase) for s in classic.stars],
            [(s.x, s.y, s.kind, s.phase) for s in purist.stars],
        )
        self.assertTrue(classic.powerups)
        self.assertFalse(purist.powerups)

    def test_pickup_collision_rect_follows_visual_bob(self):
        from botyaraplane.world.pickups import PowerUp, Star
        star = Star(100, 100)
        star.phase = 0
        first = star.rect.y
        star.phase = 3.141592653589793 / 2
        self.assertNotEqual(star.rect.y, first)
        power = PowerUp(100, 100, "shield")
        power.phase = 0
        first = power.rect.y
        power.phase = 3.141592653589793 / 2
        self.assertNotEqual(power.rect.y, first)

    def test_biome_music_tracks_are_registered(self):
        from botyaraplane.music import ALL_SONGS, BIOME_TRACKS
        self.assertEqual(set(BIOME_TRACKS), {"grass", "dirt", "snow", "ice", "rock"})
        self.assertTrue(all(track in ALL_SONGS for track in BIOME_TRACKS.values()))

    def test_window_captions_for_scenes_and_game_over(self):
        app = self.app
        app.replace(MenuScene(app))
        app._sync_caption()
        self.assertEqual(pygame.display.get_caption()[0], 'botyaraplane')
        scene = PlayScene(app)
        app.push(scene)
        app._sync_caption()
        self.assertIn(app.settings.plane, pygame.display.get_caption()[0])
        scene.state = 'over'
        app._sync_caption()
        self.assertIn('Game over', pygame.display.get_caption()[0])
        app.push(SettingsScene(app))
        app._sync_caption()
        self.assertIn('Settings', pygame.display.get_caption()[0])

    def test_all_award_rules_run_on_a_qualified_profile(self):
        from botyaraplane.achievements import AWARDS, evaluate
        from botyaraplane.constants import PLANE_COLORS
        profile = Profile(
            games=1,
            total_stars=100,
            unlocked=list(PLANE_COLORS),
        )
        run = {
            "score": 50,
            "stars": 10,
            "perfects": 5,
            "time": 60.0,
            "biomes": 5,
            "shield_saves": 1,
            "difficulty": "hard",
        }
        self.assertEqual(set(evaluate(run, profile)), {award.key for award in AWARDS})

    def test_music_defaults_and_tracks(self):
        from botyaraplane.music import SONGS, _render_song_py
        self.assertEqual(Settings().music_volume, 0.5)
        self.assertEqual(set(SONGS), {'menu', 'game', 'game_alt'})
        for song in SONGS.values():
            self.assertTrue(any(_render_song_py(song, 2000)))

    def test_slider_drag_release_outside(self):
        values = []
        row = SliderRow(pygame.Rect(10, 10, 400, 40), 'volume', lambda: 0.5, values.append)
        widgets = WidgetList([row])
        widgets.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=row.bar_rect.center), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(500, 100), buttons=(1, 0, 0), rel=(1, 1)), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(500, 100)), self.app)
        self.assertFalse(row.pressed)
        self.assertEqual(values[-1], 1.0)

    def test_hover_clears_and_is_silenced(self):
        button = Button(pygame.Rect(10, 10, 100, 40), 'test', lambda app: None)
        widgets = WidgetList([button])
        self.app.audio.suppress_hover()
        with patch.object(self.app.audio, 'play') as play:
            self.app.audio.play_hover()
            play.assert_not_called()
        widgets.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(20, 20), buttons=(0, 0, 0), rel=(1, 1)), self.app)
        widgets.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(200, 200), buttons=(0, 0, 0), rel=(1, 1)), self.app)
        self.assertIsNone(widgets.focused)
        self.assertFalse(button.hovered)

    def test_slow_motion_recovers_gradually(self):
        scene = PlayScene(self.app)
        scene.powers['slowmo'] = 0.2
        scene.update(0.1)
        self.assertEqual(scene.slowmo_scale, SLOWMO_FACTOR)
        scene.update(0.15)
        self.assertGreater(scene.slowmo_scale, SLOWMO_FACTOR)
        self.assertLess(scene.slowmo_scale, 1.0)
        scene.update(1.0)
        self.assertEqual(scene.slowmo_scale, 1.0)

    def test_release_version_and_emote_lifetime(self):
        self.assertEqual(__version__, '0.1.4')
        scene = PlayScene(self.app)
        scene._show_emote('emote_faceSad')
        self.assertEqual(scene.emotes[0].life, 3.0)
        self.assertIn(scene.emotes[0].style, (1, 2, 5))
        surface = pygame.Surface((800, 480), pygame.SRCALPHA)
        scene._draw_emotes(surface)  # verifies selected-style asset path exists
        scene.update(3.1)
        self.assertFalse(scene.emotes)

    def test_combo_chain_window_and_milestones(self):
        from botyaraplane.scenes.play import COMBO_WINDOW
        scene = PlayScene(self.app)
        self.assertEqual(scene._register_combo(), (1, 0))
        self.assertEqual(scene._register_combo(), (2, 0))
        self.assertEqual(scene._register_combo(), (3, 1))  # first milestone
        self.assertEqual(scene.stars, 1)
        # the chain dies once the window runs out
        scene.combo_timer = 0.05
        scene.update(0.1)
        self.assertEqual(scene.combo, 0)
        self.assertEqual(scene._register_combo(), (1, 0))
        self.assertEqual(scene.stars, 1)  # a fresh chain starts without a bonus
        # milestones x3 / x5 / x8 pay once each; x2, x4, ... stay silent
        scene.combo_timer = COMBO_WINDOW
        bonuses = [scene._register_combo()[1] for _ in range(10)]  # combos 2..11
        self.assertEqual(bonuses, [0, 1, 0, 2, 0, 0, 3, 0, 0, 0])

    def test_emote_follows_plane_and_fades_cleanly(self):
        scene = PlayScene(self.app)
        scene._show_emote("emote_faceSad")
        emote = scene.emotes[0]
        # the emote re-anchors to the plane on every frame
        scene.plane.y = 120.0
        first = scene._emote_center(emote)
        scene.plane.y = 320.0
        second = scene._emote_center(emote)
        self.assertEqual(second[1] - first[1], 200)
        # exactly three seconds of life, with a float-up while it lives
        self.assertEqual(emote.duration, 3.0)
        scene.update(0.2)
        self.assertGreater(emote.rise, 0.0)
        self.assertLess(emote.life, 3.0)
        # the fade must not paint a dark box: transparent corners stay untouched
        emote.life = 0.2  # partially transparent, mid-fade-out
        background = pygame.Surface((800, 480))
        background.fill((255, 0, 255))
        scene._draw_emotes(background)
        cx, cy = scene._emote_center(emote)
        self.assertEqual(background.get_at((cx - 19, cy - 19))[:3], (255, 0, 255))
        self.assertNotEqual(background.get_at((cx, cy))[:3], (255, 0, 255))

    def test_hud_digits_render_from_the_double_set(self):
        from botyaraplane.assets import assets
        digit = assets.hud_digit("0", 0.56)
        self.assertTrue(40 <= digit.get_height() <= 46)  # ~44 px glyph
        widths = [assets.hud_digit(c, 0.56).get_width() for c in "104"]
        expected = sum(widths) + 2 * assets.hud_digit_gap(digit)
        self.assertEqual(assets.hud_number_width(104, 0.56), expected)

    def test_alpha_multiplication_preserves_transparent_pixels(self):
        from botyaraplane.assets import assets
        sprite = assets.image('puffSmall.png').copy()
        sprite.fill((255, 255, 255, 100), special_flags=pygame.BLEND_RGBA_MULT)
        self.assertEqual(sprite.get_at((0, 0)).a, 0)
        target = pygame.Surface(sprite.get_size()).convert()
        target.fill((100, 150, 200))
        target.blit(sprite, (0, 0))
        self.assertEqual(target.get_at((0, 0))[:3], (100, 150, 200))

    def test_biomes_change_after_rocks_not_bonus_points(self):
        scene = PlayScene(self.app)
        scene.state = "playing"
        scene.field.enabled = False
        scene.plane.y = 200
        scene.plane.angle = 0
        for index in range(THEME_EVERY + 1):
            pair = RockPair(scene.plane.x - ROCK_W - 1, scene.plane.y - 90, 180,
                            theme_at(0), index)
            scene.field.pairs = [pair]
            scene.update(0)
            self.assertTrue(pair.scored)
            self.assertEqual(scene.obstacles_passed, index + 1)
            self.assertEqual(scene.score, (index + 1) * 2)
            self.assertEqual(scene.perfects, index + 1)
            self.assertEqual(scene.theme_index, (index + 1) // THEME_EVERY)
        self.assertEqual(scene.biomes_seen, {"grass", "dirt"})
        scene.score = 999
        scene._maybe_change_theme()
        self.assertEqual(scene.theme_index, 1)

    def test_sfx_gain_is_per_channel_not_shared_sound(self):
        audio = self.app.audio
        self.addCleanup(setattr, audio, "available", audio.available)
        audio.available = True
        sound = Mock()
        channel = Mock()
        with patch("botyaraplane.audio.assets.sound", return_value=sound), patch(
            "botyaraplane.audio.pygame.mixer.find_channel", return_value=channel
        ):
            audio.play("point", 0.5)
        sound.set_volume.assert_not_called()
        channel.set_volume.assert_called_once_with(min(1.0, audio.sfx_gain * 0.5))
        channel.play.assert_called_once_with(sound)

    def test_pause_uses_the_custom_pause_binding(self):
        old_binds = dict(self.app.settings.keybinds)
        self.addCleanup(setattr, self.app.settings, "keybinds", old_binds)
        self.app.settings.bind("pause", pygame.K_f)
        scene = PlayScene(self.app)
        self.app.push(scene)
        scene._pause()
        pause = self.app.scene
        self.assertIsInstance(pause, PauseScene)
        pause.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=0))
        self.assertIs(self.app.scene, scene)

    def test_pause_difficulty_change_only_applies_to_the_next_run(self):
        self.app.settings.difficulty = "easy"
        scene = PlayScene(self.app)
        self.app.push(scene)
        scene._pause()
        self.assertIsInstance(self.app.scene, PauseScene)
        self.app.push(SettingsScene(self.app))
        self.app.settings.difficulty = "hard"
        self.app.pop()
        self.app.pop()
        self.assertIs(self.app.scene, scene)
        self.assertEqual(scene.difficulty, "easy")
        self.assertIs(scene.config, DIFFICULTIES["easy"])
        scene.score = 12
        scene.state = "playing"
        scene._finish()
        self.assertEqual(self.app.profile.best_for("easy"), 12)
        self.assertEqual(self.app.profile.best_for("hard"), 0)
        self.assertEqual(self.app.profile.records[0]["difficulty"], "easy")
        self.assertEqual(PlayScene(self.app).difficulty, "hard")

    def test_difficulty_scales_the_speed_ramp(self):
        for difficulty, config in DIFFICULTIES.items():
            self.app.settings.difficulty = difficulty
            scene = PlayScene(self.app)
            self.assertEqual(scene.speed, config["speed"])
            scene.score = 1
            self.assertAlmostEqual(scene.speed - config["speed"], SPEED_RAMP * config["score_mult"])
            scene.score = 1000
            self.assertEqual(scene.speed, config["max_speed"])

    def test_ground_collision_follows_the_visible_hills(self):
        scene = PlayScene(self.app)
        scene.state = "playing"
        scene.plane.y = scene.ground.top - 19
        scene.plane.angle = 0
        hill = scene.ground.top - 10
        with patch.object(scene.ground, "top_at", return_value=hill):
            self.assertLess(scene.plane.hit_rect.bottom, scene.ground.top + 12)
            scene._check_collisions()
            self.assertEqual(scene.state, "dying")
            self.assertEqual(scene.plane.y, hill - 10)
            scene.state = "playing"
            scene.plane.shield = True
            scene._check_collisions()
            self.assertFalse(scene.plane.shield)
            self.assertEqual(scene.plane.y, hill - 40)
            self.assertEqual(scene.shield_saves, 1)

    def test_shield_shattered_rock_still_counts_without_perfect_bonus(self):
        scene = PlayScene(self.app)
        scene.state = "playing"
        scene.field.enabled = False
        scene.plane.y = 200
        scene.plane.angle = 0
        pair = RockPair(scene.plane.x - ROCK_W - 1, scene.plane.y - 90, 180, theme_at(0), 0)
        scene.field.pairs = [pair]
        scene._shatter(pair)
        self.assertIn(pair, scene.field.pairs)
        self.assertFalse(pair.collides(scene.plane.mask_rect, scene.plane.mask()))
        scene.update(0)
        self.assertEqual(scene.score, 1)
        self.assertEqual(scene.perfects, 0)
        self.assertEqual(scene.obstacles_passed, 1)
        scene.update(0)
        self.assertEqual(scene.score, 1)

    def test_low_particle_budget_still_distributes_rings_evenly(self):
        particles = ParticleSystem(0.5)
        particles.ring(0, 0, count=8)
        self.assertEqual(len(particles.items), 4)
        self.assertGreater(particles.items[0].vx, 0)
        self.assertGreater(particles.items[1].vy, 0)
        self.assertLess(particles.items[2].vx, 0)
        self.assertLess(particles.items[3].vy, 0)

    def test_cosmetic_randomness_does_not_change_obstacle_rolls(self):
        config = {**DIFFICULTIES["normal"], "star_chance": 1.0}
        first = ObstacleField(config, rng=random.Random(123))
        second = ObstacleField(config, rng=random.Random(123))
        with patch("botyaraplane.world.obstacles.POWERUP_CHANCE", 1.0):
            for index in range(10):
                random.seed(index * 100)
                for _ in range(index * 7):
                    random.random()
                a = first.spawn(index * 300)
                b = second.spawn(index * 300)
                self.assertEqual((a.gap_top, a.gap_h), (b.gap_top, b.gap_h))
        self.assertTrue(first.stars)
        self.assertTrue(first.powerups)
        self.assertEqual([(s.x, s.y, s.kind) for s in first.stars],
                         [(s.x, s.y, s.kind) for s in second.stars])
        self.assertEqual([(p.x, p.y, p.kind) for p in first.powerups],
                         [(p.x, p.y, p.kind) for p in second.powerups])

    def test_hangar_grants_all_planes_award_immediately_once(self):
        self.app.profile.unlocked = ["Blue", "Green", "Red"]
        self.app.profile.stars = 260
        scene = HangarScene(self.app)
        scene.select("Yellow")
        scene._activate()
        self.assertEqual(self.app.profile.stars, 0)
        self.assertIn("all_planes", self.app.profile.awards)
        titles = [toast.title for toast in self.app.toasts.items]
        self.assertEqual(titles.count(achievement_text("all_planes", "name")), 1)
        scene._activate()
        self.assertEqual([toast.title for toast in self.app.toasts.items], titles)

    def test_window_scale_setting_follows_the_size_actually_shown(self):
        original = self.app.settings.window_scale
        self.addCleanup(setattr, self.app.settings, "window_scale", original)
        self.addCleanup(self.app.apply_display)
        self.app.settings.fullscreen = False
        self.app.settings.window_scale = 3
        with patch.object(pygame.display, "get_desktop_sizes", return_value=[(800, 600)]):
            self.app.apply_display()
        self.assertEqual(self.app.settings.window_scale, 1)
        self.assertEqual(self.app.screen.get_size(), (800, 480))

    def test_option_row_click_zones_match_the_arrows(self):
        values = [1, 2, 3]
        current = {"v": 2}
        row = OptionRow(pygame.Rect(0, 0, 650, 40), "scale", values,
                        lambda: current["v"], lambda v: current.update(v=v))
        right = row.rect.right
        row.on_mouse_down((right - 200, 20), self.app)  # left chevron zone
        self.assertEqual(current["v"], 1)
        row.on_mouse_down((right - 30, 20), self.app)   # right chevron zone
        self.assertEqual(current["v"], 2)

    def test_records_pages_expose_all_ten_results(self):
        self.app.profile.records = [{"score": score, "stars": 1, "difficulty": "normal",
                                     "plane": "Blue", "date": "01.01.26"}
                                    for score in range(10, 0, -1)]
        scene = RecordsScene(self.app)
        rows = scene._rows_per_page()
        self.assertEqual(rows, 7)
        self.assertEqual(scene._page_count(), 2)
        surface = pygame.Surface((800, 480))
        scene.draw_content(surface)
        scene.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
        self.assertEqual(scene.page, 1)
        with patch.object(self.app.fonts, "draw", wraps=self.app.fonts.draw) as draw:
            scene.draw_content(surface)
        drawn = [call.args[1] for call in draw.call_args_list]
        self.assertIn("1", drawn)
        self.assertNotIn("7", drawn)
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_HOME, mod=0))
        self.assertEqual(scene.page, 0)
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_END, mod=0))
        self.assertEqual(scene.page, 1)
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN, mod=0))
        self.assertEqual(scene.page, 1)

    def test_game_over_keyboard_activates_the_focused_button(self):
        for key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.app.replace(MenuScene(self.app))
            scene = PlayScene(self.app)
            self.app.push(scene)
            scene.state = "over"
            scene._build_over_buttons()
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0))
            self.assertEqual(scene.widgets.index, 1)
            scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
            self.assertIsInstance(self.app.scene, MenuScene)
        scene = PlayScene(self.app)
        self.app.push(scene)
        scene.state = "over"
        scene._build_over_buttons()
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r, mod=0))
        self.assertIsInstance(self.app.scene, PlayScene)
        self.assertIsNot(self.app.scene, scene)

    def test_shift_tab_reverses_generic_menu_focus(self):
        widgets = WidgetList([Button(pygame.Rect(0, 0, 20, 20), str(i)) for i in range(3)])
        widgets.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=pygame.KMOD_SHIFT), self.app)
        self.assertEqual(widgets.index, 2)
        widgets.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=0), self.app)
        self.assertEqual(widgets.index, 0)

    def test_captions_and_mute_toast_follow_russian_language(self):
        set_language("ru")
        self.app.push(SettingsScene(self.app))
        self.app._sync_caption()
        self.assertIn("Настройки", pygame.display.get_caption()[0])
        self.app.pop()
        scene = PlayScene(self.app)
        self.app.push(scene)
        self.app._sync_caption()
        self.assertIn("Полёт", pygame.display.get_caption()[0])
        scene.state = "over"
        self.app._sync_caption()
        self.assertIn("Игра окончена", pygame.display.get_caption()[0])
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0))
        self.app._pump_events()
        self.assertEqual(self.app.toasts.items[-1].title, t("audio.muted"))
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0))
        self.app._pump_events()
        self.assertEqual(self.app.toasts.items[-1].title, t("audio.unmuted"))


class PersistenceRegressions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.patcher = patch("botyaraplane.paths.data_dir", return_value=self.path)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_settings_ignore_wrong_json_shapes_and_invalid_values(self):
        file = self.path / "settings.json"
        for bad in ("null", "[]", "42", "{broken"):
            file.write_text(bad, encoding="utf-8")
            self.assertEqual(Settings.load(), Settings())
        file.write_text(json.dumps({"language": [], "difficulty": {}, "plane": "Purple",
                                    "window_scale": True, "fullscreen": "false", "muted": "false",
                                    "master_volume": None, "music_volume": "NaN",
                                    "sfx_volume": "not a number"}), encoding="utf-8")
        self.assertEqual(Settings.load(), Settings())

    def test_profile_recovers_invalid_fields_and_sanitizes_records(self):
        file = self.path / "profile.json"
        for bad in ("null", "[]", "42", "{broken"):
            file.write_text(bad, encoding="utf-8")
            self.assertEqual(Profile.load(), Profile())
        file.write_text(json.dumps({"best": {"normal": "12", "wrong": 99}, "unlocked": [None, "Red", "Red", []],
                                    "awards": [[], "first_flight", "first_flight"], "stars": "8", "games": None,
                                    "total_distance": "NaN", "playtime": -2,
                                    "records": [None, {}, {"score": "6", "plane": [], "difficulty": [], "date": 2}]}),
                        encoding="utf-8")
        profile = Profile.load()
        self.assertEqual(profile.best, {"normal": 12})
        self.assertEqual(profile.unlocked, ["Blue", "Red"])
        self.assertEqual(profile.awards, ["first_flight"])
        self.assertEqual(profile.stars, 8)
        self.assertEqual(profile.games, 0)
        self.assertEqual(profile.total_distance, 0.0)
        self.assertEqual(profile.playtime, 0.0)
        self.assertEqual(profile.records, [{"score": 6, "stars": 0, "plane": "Blue",
                                            "difficulty": "normal", "date": ""}])

    def test_unknown_plane_cannot_be_bought_for_free(self):
        profile = Profile(stars=10)
        self.assertFalse(profile.can_afford("Purple"))
        self.assertFalse(profile.buy("Purple"))
        self.assertEqual(profile.stars, 10)
        self.assertEqual(profile.unlocked, ["Blue"])

    def test_tied_records_keep_the_most_recent_run(self):
        profile = Profile()
        profile.register_run({"score": 8, "plane": "Green"})
        profile.register_run({"score": 8, "plane": "Red"})
        self.assertEqual([record["plane"] for record in profile.records], ["Red", "Green"])

    def test_mode_records_and_ghost_are_persistent_and_independent(self):
        profile = Profile()
        profile.register_run({"score": 8, "plane": "Blue", "difficulty": "normal"})
        profile.register_run({"score": 12, "plane": "Blue", "difficulty": "normal", "mode": "daily"})
        self.assertEqual(profile.best_for("normal"), 8)
        self.assertEqual(profile.best_for("normal", "daily"), 12)
        profile.save_ghost("normal", "daily", [[0, 190, 200, 0], [1, 190, 180, -20]])
        profile.save()
        loaded = Profile.load()
        self.assertEqual(loaded.best_for("normal", "daily"), 12)
        self.assertEqual(loaded.ghost_for("normal", "daily")[1][2], 180.0)

    def test_failed_settings_save_stays_dirty_for_retry(self):
        settings = Settings()
        settings.touch()
        with patch("botyaraplane.paths.write_json", side_effect=OSError("disk full")):
            settings.save()
        self.assertTrue(settings._dirty)
        settings.save_if_dirty()
        self.assertFalse(settings._dirty)
        self.assertTrue((self.path / "settings.json").exists())

    def test_failed_atomic_save_leaves_original_file_intact(self):
        file = self.path / "profile.json"
        file.write_text('{"stars": 5}', encoding="utf-8")
        with patch("botyaraplane.paths.json.dump", side_effect=OSError("disk full")):
            Profile(stars=99).save()
        self.assertEqual(file.read_text(encoding="utf-8"), '{"stars": 5}')
        self.assertEqual(list(self.path.iterdir()), [file])


if __name__ == '__main__':
    unittest.main()
