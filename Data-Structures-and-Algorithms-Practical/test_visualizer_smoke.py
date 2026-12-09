import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, "Pygame is required for the standalone visualizer.")
class VisualizerSmokeTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.original_event_get = pygame.event.get
        self.original_display_flip = pygame.display.flip
        self.events_read = 0
        self.frames_presented = 0
        self.event_batches = [
            [],
            [pygame.event.Event(pygame.QUIT)],
        ]
        pygame.event.get = self._events_for_one_frame
        pygame.display.flip = self._record_frame

    def tearDown(self):
        pygame.event.get = self.original_event_get
        pygame.display.flip = self.original_display_flip
        pygame.quit()

    def _events_for_one_frame(self):
        self.events_read += 1
        if self.event_batches:
            return self.event_batches.pop(0)
        return [pygame.event.Event(pygame.QUIT)]

    def _record_frame(self):
        self.frames_presented += 1
        self.original_display_flip()

    def test_main_menu_draws_and_exits_on_window_close(self):
        from dsa_visualizer.main import run_main_menu

        run_main_menu()

        self.assertEqual(self.frames_presented, 1)

    def test_every_graphical_menu_route_draws_and_handles_window_close(self):
        from dsa_visualizer.main import menu_buttons

        routes = [(button.label, action) for button, action in menu_buttons() if action != "exit"]
        self.assertEqual(len(routes), 24)

        for label, action in routes:
            with self.subTest(route=label):
                self.events_read = 0
                self.frames_presented = 0
                self.event_batches = [
                    [],
                    [pygame.event.Event(pygame.QUIT)],
                ]
                action()
                self.assertEqual(self.frames_presented, 1)

    def test_menu_restores_window_title_after_returning_from_topic(self):
        from dsa_visualizer.main import run_menu_choice

        self.event_batches = [
            [],
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
        ]
        pygame.display.set_mode((1280, 720))
        pygame.display.set_caption("INTELLIBIZ DSA VISUALIZER")

        run_menu_choice(2)

        self.assertEqual(pygame.display.get_caption()[0], "INTELLIBIZ DSA VISUALIZER")
        self.assertEqual(self.frames_presented, 1)

    def test_phase_four_menu_choices_fit_without_overlapping(self):
        from dsa_visualizer.common import WINDOW_HEIGHT, WINDOW_WIDTH
        from dsa_visualizer.main import menu_buttons

        buttons = menu_buttons()
        phase_four = [button for button, _action in buttons if button.label.startswith("22. ")]
        exit_button = next(button for button, action in buttons if action == "exit")
        self.assertEqual(len(phase_four), 1)
        for button in phase_four:
            self.assertLessEqual(button.rect.right, WINDOW_WIDTH)
            self.assertLessEqual(button.rect.bottom, WINDOW_HEIGHT)
            self.assertLessEqual(
                pygame.font.SysFont("arial", 22).size(button.label)[0],
                button.rect.width - 16,
            )
        self.assertLessEqual(exit_button.rect.right, WINDOW_WIDTH)
        self.assertLessEqual(exit_button.rect.bottom, WINDOW_HEIGHT)
        self.assertTrue(all(not exit_button.rect.colliderect(button.rect) for button, _action in buttons if button is not exit_button))

    def test_all_selected_algorithm_and_data_views_have_unique_visible_menu_entries_that_fit(self):
        from dsa_visualizer.common import WINDOW_HEIGHT, WINDOW_WIDTH
        from dsa_visualizer.main import menu_buttons

        routes = [(button, action) for button, action in menu_buttons() if action != "exit"]
        self.assertEqual(len(routes), 24)
        self.assertEqual(len({button.label.split(".", 1)[0] for button, _action in routes}), 24)
        self.assertFalse(any(button.label.endswith(". Heap") for button, _action in routes))
        self.assertTrue(any(button.label == "20. Priority Queue" for button, _action in routes))
        self.assertTrue(any(button.label == "13. BFS (Breadth-First)" for button, _action in routes))
        self.assertTrue(any(button.label == "17. Merge Sort" for button, _action in routes))
        self.assertFalse(any("DFS" in button.label or "Quick Sort" in button.label for button, _action in routes))
        self.assertTrue(any(button.label == "24. Arrays" for button, _action in routes))
        self.assertFalse(any("Dijkstra" in button.label or "Hash Map" in button.label for button, _action in routes))
        self.assertTrue(any(button.label == "30. Business Analysis Integration" for button, _action in routes))
        self.assertTrue(any(button.label == "31. Dataset Input and Handling" for button, _action in routes))
        for button, _action in routes:
            self.assertGreaterEqual(button.rect.left, 0)
            self.assertGreaterEqual(button.rect.top, 0)
            self.assertLessEqual(button.rect.right, WINDOW_WIDTH)
            self.assertLessEqual(button.rect.bottom, WINDOW_HEIGHT)
            self.assertLessEqual(pygame.font.SysFont("arial", 22).size(button.label)[0], button.rect.width - 16)

    def test_priority_queue_visual_interaction_inserts_processes_and_resets(self):
        from dsa_visualizer import priority_queue_visual as visual

        self.event_batches = [
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(560, 670))],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(720, 670))],
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(1100, 670))],
        ]
        with patch.object(visual, "draw_text", wraps=visual.draw_text) as draw_text:
            visual.run_priority_queue_screen()
        displayed = [call.args[1] for call in draw_text.call_args_list if len(call.args) > 1]
        self.assertTrue(any("Inserted " in text for text in displayed))
        self.assertTrue(any("Processed " in text for text in displayed))
        self.assertTrue(any("Reset to the initial" in text for text in displayed))
        self.assertGreaterEqual(self.frames_presented, 3)

    def test_button_labels_are_vertically_centered_in_their_rectangles(self):
        from dsa_visualizer import common

        button = common.Button(10, 20, 160, 44, "Example")
        surface = pygame.Surface((200, 100))
        with patch.object(common, "draw_text") as draw_text:
            button.draw(surface)

        self.assertEqual(draw_text.call_args.args[3], button.rect.centery - 11)

    def test_stack_nodes_use_readable_text_colors(self):
        from data import business_data
        from dsa_visualizer import stack_visual
        from dsa_visualizer.common import COLORS

        order_ids = [record["Order ID"] for record in business_data[:4]]
        with patch.object(stack_visual, "draw_text", wraps=stack_visual.draw_text) as draw_text:
            stack_visual.run_stack_screen()

        node_calls = {
            call.args[1]: call.kwargs["color"]
            for call in draw_text.call_args_list
            if len(call.args) > 1 and call.args[1] in order_ids
        }
        self.assertEqual(node_calls[order_ids[-1]], COLORS["bg"])
        for order_id in order_ids[:-1]:
            self.assertEqual(node_calls[order_id], COLORS["text"])
