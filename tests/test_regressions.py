"""Headless regression checks for UI input, alpha and slow motion."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["BOTYARAPLANE_DATA_DIR"] = tempfile.mkdtemp()

import pygame
from botyaraplane import __version__
from botyaraplane.app import App
from botyaraplane.scenes.menu import MenuScene
from botyaraplane.scenes.settings_scene import SettingsScene
from botyaraplane.scenes.play import PlayScene
from botyaraplane.constants import SLOWMO_FACTOR
from botyaraplane.ui import Button, SliderRow, WidgetList


class Regressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = App()

    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown()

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

    def test_music_defaults_and_tracks(self):
        from botyaraplane.settings import Settings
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
        self.assertEqual(__version__, '0.1.1')
        scene = PlayScene(self.app)
        scene._show_emote('emote_faceSad')
        self.assertEqual(scene.emotes[0].life, 3.0)
        self.assertIn(scene.emotes[0].style, (1, 2, 5))
        surface = pygame.Surface((800, 480), pygame.SRCALPHA)
        scene._draw_emotes(surface)  # verifies selected-style asset path exists
        scene.update(3.1)
        self.assertFalse(scene.emotes)

    def test_alpha_multiplication_preserves_transparent_pixels(self):
        from botyaraplane.assets import assets
        sprite = assets.image('puffSmall.png').copy()
        sprite.fill((255, 255, 255, 100), special_flags=pygame.BLEND_RGBA_MULT)
        self.assertEqual(sprite.get_at((0, 0)).a, 0)
        target = pygame.Surface(sprite.get_size()).convert()
        target.fill((100, 150, 200))
        target.blit(sprite, (0, 0))
        self.assertEqual(target.get_at((0, 0))[:3], (100, 150, 200))


if __name__ == '__main__':
    unittest.main()
