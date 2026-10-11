# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_cover.py
# ==============================================================================
"""The cover: its six pictures are computed by the cores, and the window opens on it, leaves it and comes back; its
journey of six cards on one thread, and the sheet of the author and the literature."""
import math

import pytest

from numerical_fundamentals import cover, i18n, integration
from numerical_fundamentals.cases import CHAPTERS
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS

def marks(picture: cover.Picture, kind: str, role: str) -> list[cover.Mark]:
    return [mark for mark in picture.marks if mark.kind == kind and mark.role == role]

# ------------------------------------------------------------------------------
# The pictures (no window)
# ------------------------------------------------------------------------------
def test_every_chapter_has_its_picture():
    assert list(cover.PICTURES) == list(CHAPTERS)                   # in the order of the journey
    for chapter in CHAPTERS:
        picture = cover.picture(chapter)
        x0, x1, y0, y1 = picture.window
        assert x0 < x1 and y0 < y1
        assert any(mark.role == cover.ANSWER for mark in picture.marks)
        for mark in picture.marks:
            assert mark.kind in (cover.LINE, cover.AREA, cover.DOTS) and mark.role in (cover.REFERENCE, cover.ANSWER, cover.SECOND,
                                                                                       cover.GUIDE, cover.AXIS)
            assert len(mark.points) >= (1 if mark.kind == cover.DOTS else 2)
            assert all(math.isfinite(x) and math.isfinite(y) for x, y in mark.points)

def test_every_answer_is_inside_its_window():
    """What a picture is about is never cut by its frame: the dots, and the method's own curves."""
    for chapter in CHAPTERS:
        picture = cover.picture(chapter)
        x0, x1, y0, y1 = picture.window
        for mark in picture.marks:
            if mark.kind == cover.DOTS or (mark.role == cover.ANSWER and chapter != 2):      # Newton's tangents: checked below
                assert all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in mark.points), (chapter, mark.role)

def test_the_two_lines_cross_at_the_solution():
    picture = cover.picture(3)
    (solution,) = marks(picture, cover.DOTS, cover.ANSWER)[0].points
    assert solution == pytest.approx((1.0, 1.0), abs=1e-14)         # A(0.5) x = (1.5, 1.5)
    for equation in marks(picture, cover.LINE, cover.REFERENCE) + marks(picture, cover.LINE, cover.SECOND):
        (xa, ya), (xb, yb) = equation.points                        # the solution lies on each line drawn
        assert (xb - xa) * (solution[1] - ya) - (yb - ya) * (solution[0] - xa) == pytest.approx(0.0, abs=1e-12)

def test_each_tangent_ends_where_the_next_begins():
    from numerical_fundamentals.explorers.roots import ROOT, cubic
    picture = cover.picture(2)
    tangents = marks(picture, cover.LINE, cover.ANSWER)
    assert len(tangents) == cover.TANGENTS and tangents[0].points[0] == (3.0, 16.0)
    for tangent, following in zip(tangents, tangents[1:], strict=False):
        (x, y), (x_next, zero) = tangent.points
        assert zero == 0.0 and y == cubic(x)
        assert following.points[0][0] == x_next                     # the iterate the tangent gave starts the next one
    (root,) = marks(picture, cover.DOTS, cover.ANSWER)[-1].points
    assert root[0] == pytest.approx(ROOT, abs=1e-8) and root[1] == 0.0

def test_the_fitted_line_leaves_residuals_orthogonal_to_the_basis():
    picture = cover.picture(4)
    residuals = [points[0][1] - points[1][1] for points in (mark.points for mark in marks(picture, cover.LINE, cover.SECOND))]
    abscissas = [mark.points[0][0] for mark in marks(picture, cover.LINE, cover.SECOND)]
    assert len(residuals) == 5
    assert sum(residuals) == pytest.approx(0.0, abs=1e-14)          # orthogonal to 1
    assert sum(r * x for r, x in zip(residuals, abscissas, strict=True)) == pytest.approx(0.0, abs=1e-14)       # and to x

def test_the_polynomial_passes_through_the_nodes():
    from numerical_fundamentals.explorers.interpolation import runge
    picture = cover.picture(5)
    (polynomial,) = marks(picture, cover.LINE, cover.ANSWER)
    (nodes,) = marks(picture, cover.DOTS, cover.REFERENCE)
    assert len(nodes.points) == cover.NODES
    drawn = dict(polynomial.points)
    for x, y in nodes.points:
        assert y == runge(x) and drawn[x] == pytest.approx(y, abs=1e-14)       # every node is a sample of the curve drawn
    assert min(y for _x, y in polynomial.points) < -0.3                         # and between them it leaves the function

def test_the_area_drawn_is_the_trapezoidal_rule():
    picture = cover.picture(6)
    (polygon,) = [mark.points for mark in picture.marks if mark.kind == cover.AREA]
    shoelace = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1], strict=True))) / 2
    assert shoelace == pytest.approx(integration.trapezoidal(math.sqrt, 0.0, 1.0, cover.NODES - 1), abs=1e-15)
    assert shoelace < 2.0 / 3.0                                     # under the integral: the chords lie under a concave curve

def test_the_trajectories_are_the_methods_steps():
    picture = cover.picture(7)
    (euler,) = marks(picture, cover.DOTS, cover.SECOND)
    (runge_kutta,) = marks(picture, cover.DOTS, cover.ANSWER)
    h = 4.0 / cover.STEPS
    assert [y for _t, y in euler.points] == pytest.approx([(1.0 - h) ** n for n in range(cover.STEPS + 1)], abs=1e-15)
    factor = 1.0 - h + h ** 2 / 2 - h ** 3 / 6 + h ** 4 / 24
    assert [y for _t, y in runge_kutta.points] == pytest.approx([factor ** n for n in range(cover.STEPS + 1)], abs=1e-15)
    assert [t for t, _y in euler.points] == [n * h for n in range(cover.STEPS + 1)]

def test_the_cover_holds_no_text_of_its_own():
    from test_i18n import PACKAGE, literal_texts
    assert literal_texts(PACKAGE / "gui" / "cover.py") == []
    assert i18n.get_text("cover.title") == "Numerical Fundamentals"
    i18n.set_language("pt_BR")
    assert i18n.get_text("cover.title") == "Numerical Fundamentals" and i18n.get_text("cover.button") == "Início"

# ------------------------------------------------------------------------------
# The spring (no window)
# ------------------------------------------------------------------------------
def test_a_spring_arrives_without_overshoot_and_is_redirected_without_a_jump():
    pytest.importorskip("PySide6")
    from numerical_fundamentals.gui.cover import Spring
    spring = Spring(0.0, response=0.3)
    spring.target = 1.0
    values = []
    for _ in range(60):                                             # half a second at 120 frames per second
        spring.advance(1 / 120)
        values.append(spring.value)
    assert all(a <= b for a, b in zip(values, values[1:], strict=False)) and max(values) <= 1.0       # critically damped
    assert values[-1] == pytest.approx(1.0, abs=1e-3) and spring.settled()
    whole = Spring(0.0, response=0.3)                               # one step of 0.1 s is two of 0.05 s: the motion is exact
    whole.target = 1.0
    whole.advance(0.1)
    halves = Spring(0.0, response=0.3)
    halves.target = 1.0
    halves.advance(0.05)
    halves.advance(0.05)
    assert whole.value == pytest.approx(halves.value, abs=1e-12) and whole.velocity == pytest.approx(halves.velocity, abs=1e-12)
    value, velocity = halves.value, halves.velocity                 # a new target in the middle of the motion
    halves.target = 0.0
    assert (halves.value, halves.velocity) == (value, velocity)     # nothing jumps: it goes on from where it is
    halves.advance(1e-6)
    assert halves.value == pytest.approx(value, abs=1e-4)
    halves.snap(0.25)
    assert (halves.value, halves.velocity, halves.target) == (0.25, 0.0, 0.25)

# ------------------------------------------------------------------------------
# The cover in the window
# ------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def qt_app():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from numerical_fundamentals.gui import style
    app = QApplication.instance() or QApplication([])
    style.apply_style(app)
    yield app

@pytest.fixture
def window(qt_app, tmp_path):
    from PySide6.QtCore import QSettings
    from numerical_fundamentals.gui.main_window import MainWindow
    w = MainWindow(settings=QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w.resize(1440, 844)
    w.show()
    qt_app.processEvents()
    yield w
    w.close()

def at(tile):
    from PySide6.QtCore import QPoint
    return QPoint(tile.width() // 2, tile.height() // 2)

def test_the_window_opens_on_the_cover(window, qt_app):
    assert window.on_cover() and window.cover.isVisibleTo(window) and not window.splitter.isVisibleTo(window)
    assert window.page_view is None                                 # no chapter is built before one is chosen
    tiles = window.cover.tiles
    assert [tile.chapter for tile in tiles] == list(CHAPTERS) and len(tiles) == 6
    assert [tile.label for tile in tiles] == ["01", "02", "03", "04", "05", "06"]
    assert [tile.title for tile in tiles] == [chapter.title for chapter in CHAPTERS.values()]
    for tile in tiles:                                              # the map is read from the chapters' own pages
        assert tile.topics == tuple(page.title for page in CHAPTER_DESIGNS[tile.chapter].fundamentals)
        assert tile.accessibleName().startswith("Chapter") and tile.isVisibleTo(window)
    assert window.cover.title.text() == "Numerical Fundamentals" and "six chapters" in window.cover.lead.text()
    assert window.cover.purpose.text() == "An interactive laboratory of numerical methods"      # what the project is
    assert all(tile.role and tile.role.endswith(".") for tile in tiles)         # each says what it adds to the story
    assert tiles[0].first and tiles[-1].last and not any(t.first or t.last for t in tiles[1:-1])      # the thread's two ends
    assert all(action.isVisible() for action in window.chapter_actions.values()) and window.cover_action.isVisible()
    assert window.cover_action.isChecked() and not any(a.isChecked() for a in window.chapter_actions.values())
    from PySide6.QtWidgets import QStatusBar
    assert window.findChild(QStatusBar) is None                     # no help line at the bottom of the window

def test_the_whole_journey_is_on_the_first_screen(window, qt_app):
    cover_view = window.cover
    assert cover_view.wide and cover_view.verticalScrollBar().maximum() == 0
    assert len({tile.height() for tile in cover_view.tiles}) == 1 and len({tile.x() for tile in cover_view.tiles}) == 1
    ys = [tile.y() for tile in cover_view.tiles]
    assert ys == sorted(ys) and len(set(ys)) == 6                   # one below the other, in the order of the journey
    assert cover_view.lede.x() + cover_view.lede.width() <= cover_view.path.x()          # the title beside the journey
    from numerical_fundamentals.gui.cover import EDGE, RAIL
    assert all(tile.picture_width(tile.width() - RAIL - EDGE) > 120 for tile in cover_view.tiles)
    window.resize(900, 700)                                         # a narrow window: the title above, and it scrolls
    qt_app.processEvents()
    qt_app.processEvents()
    assert not cover_view.wide and cover_view.verticalScrollBar().maximum() > 0
    assert cover_view.lede.y() + cover_view.lede.height() <= cover_view.path.y() + 1
    assert cover_view.body.width() <= cover_view.viewport().width()                     # never wider than the window
    from numerical_fundamentals.gui.cover import ChapterTile
    for tile in cover_view.tiles:                                   # every fundamental whole, on a line of its own if need be
        width = ChapterTile.text_width(tile.width())
        assert " ".join(tile.topic_lines(width)).replace("  ·  ", " ").split() == " ".join(tile.topics).split()
    window.resize(560, 700)                                         # narrower still: a card without its picture, never cut
    qt_app.processEvents()
    qt_app.processEvents()
    assert cover_view.body.width() <= cover_view.viewport().width()
    assert all(tile.picture_width(tile.width() - RAIL - EDGE) == 0 for tile in cover_view.tiles)

def test_a_click_opens_the_chapter_and_the_cover_button_comes_back(window, qt_app):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from numerical_fundamentals.gui.page_views import OverviewView
    QTest.mouseClick(window.cover.tiles[3], Qt.LeftButton, pos=at(window.cover.tiles[3]))
    qt_app.processEvents()
    assert not window.on_cover() and window.chapter == 5 and isinstance(window.page_view, OverviewView)
    assert window.chapter_actions[5].isChecked() and all(action.isVisible() for action in window.chapter_actions.values())
    assert window.cover_action.isVisible() and window.cover_action.text() == "Home" and not window.cover_action.isChecked()
    assert window.cover_button.toolButtonStyle() == Qt.ToolButtonTextBesideIcon
    window.resize(1000, 700)                                        # a narrow window: the button keeps its icon and its tip
    qt_app.processEvents()
    assert window.cover_button.toolButtonStyle() == Qt.ToolButtonIconOnly and "Alt+Home" in window.cover_action.toolTip()
    assert window.splitter.isVisibleTo(window) and not window.cover.isVisibleTo(window)
    lab = window.page_view.labs["interpolation.overview"]           # a state changed in the chapter is kept across the cover
    changed = lab.settings | {"n": 11}
    lab.settings = changed
    window.cover_action.trigger()
    qt_app.processEvents()
    assert window.on_cover() and window.cover.last == 3
    assert window.cover_action.isChecked() and not any(a.isChecked() for a in window.chapter_actions.values())
    assert all((tile.press.value, tile.appear.value) == (0.0, 1.0) for tile in window.cover.tiles)
    window.select_chapter(5)
    assert window.page_view.labs["interpolation.overview"].settings == changed
    assert window.chapter_actions[5].isChecked() and not window.cover_action.isChecked()


def test_the_chapter_bar_works_from_the_cover(window, qt_app):
    from numerical_fundamentals.gui.page_views import OverviewView
    assert window.on_cover()
    window.chapter_actions[2].trigger()                             # the bar is the same on the cover as in a chapter
    qt_app.processEvents()
    assert not window.on_cover() and window.chapter == 2 and isinstance(window.page_view, OverviewView)
    assert window.chapter_actions[2].isChecked() and not window.cover_action.isChecked()
    window.cover_action.trigger()
    qt_app.processEvents()
    assert window.on_cover() and window.cover_action.isChecked() and not window.chapter_actions[2].isChecked()
    window.chapter_actions[2].trigger()                             # the chapter just left, chosen again from the cover
    qt_app.processEvents()
    assert not window.on_cover() and window.chapter_actions[2].isChecked()

def test_a_press_answers_at_once_and_leaving_the_tile_cancels_it(window, qt_app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    tile = window.cover.tiles[0]
    opened = []
    window.cover.chapter_requested.disconnect(window.select_chapter)
    window.cover.chapter_requested.connect(opened.append)
    QTest.mousePress(tile, Qt.LeftButton, pos=at(tile))
    assert tile.held and tile.press.target == 1.0                   # on the press, not on the release
    QTest.mouseMove(tile, QPoint(-40, -40))
    assert tile.press.target == 0.0                                 # dragged away: let go
    QTest.mouseMove(tile, at(tile))
    assert tile.press.target == 1.0                                 # dragged back: pressed again
    QTest.mouseMove(tile, QPoint(-40, -40))
    QTest.mouseRelease(tile, Qt.LeftButton, pos=QPoint(-40, -40))
    assert opened == [] and not tile.held and window.on_cover()     # released outside: nothing opens
    QTest.mouseClick(tile, Qt.LeftButton, pos=at(tile))
    assert opened == [3]

def test_the_keys_of_the_cover(window, qt_app):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QFocusEvent
    from PySide6.QtTest import QTest
    cover_view = window.cover
    opened = []
    cover_view.chapter_requested.disconnect(window.select_chapter)
    cover_view.chapter_requested.connect(opened.append)
    cover_view.setFocus()
    QTest.keyClick(cover_view, Qt.Key_Right)                        # the first arrow puts the keys on the first tile
    assert cover_view.focusWidget() is cover_view.tiles[0]
    QTest.keyClick(cover_view.tiles[0], Qt.Key_Down)                # the journey has one direction: down is the next
    QTest.keyClick(cover_view.tiles[1], Qt.Key_Down)
    assert cover_view.focusWidget() is cover_view.tiles[2] and cover_view.last == 2
    QTest.keyClick(cover_view.tiles[2], Qt.Key_Up)
    assert cover_view.focusWidget() is cover_view.tiles[1]
    QTest.keyClick(cover_view.tiles[1], Qt.Key_Right)               # the horizontal arrows read the same way
    QTest.keyClick(cover_view.tiles[2], Qt.Key_Right)
    QTest.keyClick(cover_view.tiles[3], Qt.Key_Right)
    assert cover_view.focusWidget() is cover_view.tiles[4]
    QTest.keyClick(cover_view.tiles[4], Qt.Key_Down)
    QTest.keyClick(cover_view.tiles[5], Qt.Key_Down)                # nothing after the last: it stays
    assert cover_view.focusWidget() is cover_view.tiles[5] and cover_view.last == 5
    for reason, shown in ((Qt.TabFocusReason, True), (Qt.MouseFocusReason, False)):      # the ring: for the keyboard only
        qt_app.sendEvent(cover_view.tiles[5], QFocusEvent(QEvent.FocusIn, reason))
        assert cover_view.tiles[5].ring is shown
    QTest.keyClick(cover_view.tiles[5], Qt.Key_Return)
    QTest.keyClick(cover_view.tiles[5], Qt.Key_2)
    QTest.keyClick(cover_view, Qt.Key_6)
    assert opened == [7, 2, 7]

def test_the_cover_speaks_portuguese_and_so_does_the_chapter_opened_from_it(window, qt_app):
    window.select_chapter(2)
    window.show_cover()
    window.change_language("pt_BR")
    qt_app.processEvents()
    assert window.on_cover()                                        # changing the language does not leave the cover
    assert [tile.title for tile in window.cover.tiles][:2] == ["Sistemas lineares", "Raízes de equações"]
    assert window.cover.tiles[0].topics == ("LU com pivoteamento", "Cholesky", "Condicionamento")
    assert "seis capítulos" in window.cover.lead.text() and window.cover.tiles[1].role.startswith("Quando K depende de u")
    assert window.cover_action.text() == "Início" and window.cover_action.isChecked()
    window.cover.tiles[1].open()
    qt_app.processEvents()
    assert window.chapter == 2 and window.cover_action.text() == "Início"
    labels = [label.text() for label in window.page_view.findChildren(type(window.cover.title)) if label.isVisibleTo(window)]
    assert "Raízes de equações" in labels

def test_a_chapter_with_no_registered_pages_keeps_its_tile(window, qt_app, monkeypatch):
    monkeypatch.delitem(CHAPTER_DESIGNS, 7)
    window.change_language("pt_BR")
    last = window.cover.tiles[-1]
    assert last.title == "Equações diferenciais ordinárias" and last.topics == () and last.topic_lines(300.0) == []
    assert window.cover.tiles[0].topics[1] == "Cholesky" and not last.grab().isNull()

def test_without_animations_a_tile_changes_at_once(window, qt_app, monkeypatch):
    from numerical_fundamentals.gui import style
    tile = window.cover.tiles[2]
    tile.rest()
    monkeypatch.setattr(style, "motion_allowed", lambda: False)
    tile.aim(tile.hover, 1.0)
    assert tile.hover.value == 1.0 and not tile.timer.isActive()
    monkeypatch.setattr(style, "motion_allowed", lambda: True)
    tile.aim(tile.hover, 0.0)
    assert tile.hover.value == 1.0 and tile.timer.isActive()        # a motion that starts from the value on screen
    tile.rest()
    assert not tile.timer.isActive()

def test_a_tile_paints_in_every_state(window, qt_app):
    tile = window.cover.tiles[5]
    for hover, press, appear, ring in ((0.0, 0.0, 1.0, False), (1.0, 0.0, 1.0, False), (1.0, 1.0, 1.0, True), (0.3, 0.6, 0.4, False)):
        tile.hover.snap(hover)
        tile.press.snap(press)
        tile.appear.snap(appear)
        tile.ring = ring
        image = tile.grab().toImage()
        assert not image.isNull() and image.width() == round(tile.width() * image.devicePixelRatio())
    tile.rest()
    image = tile.grab().toImage()
    row = {image.pixelColor(x, image.height() // 3).rgb() for x in range(image.width())}
    assert len(row) > 3                                             # the picture is there: more than the card and its edge

# ------------------------------------------------------------------------------
# The sheet of the author and the literature
# ------------------------------------------------------------------------------
def test_the_story_is_told_in_both_languages_by_every_chapter():
    for language in ("en", "pt_BR"):
        for chapter in CHAPTERS:
            assert i18n.has_text(f"cover.role.{chapter}", language)
            assert len(i18n.catalog(language)[f"cover.role.{chapter}"]) < 110       # one sentence, not a paragraph
    for key in ("cover.author_name", "cover.author_url", "cover.book_title", "cover.book_authors", "cover.book_edition"):
        assert i18n.catalog("en")[key] == i18n.catalog("pt_BR")[key]        # names, a title and an address are not translated
    assert i18n.catalog("en")["cover.author_url"] == "https://www.linkedin.com/in/cassio-murakami"
    assert "Humes" in i18n.catalog("en")["cover.book_authors"] and "1984" in i18n.catalog("en")["cover.book_edition"]

def test_the_sheet_comes_from_the_right_edge_and_goes_back_there(window, qt_app, monkeypatch):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from numerical_fundamentals.gui import style
    monkeypatch.setattr(style, "motion_allowed", lambda: False)     # the end states, at once
    cover_view = window.cover
    sheet, button = cover_view.about, cover_view.about_button
    assert not sheet.isVisible() and not button.active and button.isVisibleTo(window)
    QTest.mouseClick(button, Qt.LeftButton, pos=button.rect().center())
    assert sheet.is_open and button.active and sheet.isVisibleTo(window)
    assert sheet.panel.x() + sheet.panel.width() == sheet.width()   # at the right edge, from top to bottom
    assert sheet.panel.height() == sheet.height() and sheet.panel.width() <= 400
    assert sheet.author_name.text() == "Cássio Murakami" and sheet.book_title.text() == "Noções de Cálculo Numérico"
    assert "ESSS" in sheet.author_role.text() and "Politécnica da USP" in sheet.author_note.text()
    assert "Politecnico di Milano" in sheet.author_note.text() and "\n" in sheet.author_note.text()
    assert "Humes" in sheet.book_authors.text() and "1984" in sheet.book_edition.text()
    QTest.keyClick(sheet.close_button, Qt.Key_Escape)               # Esc: back where it came from
    assert not sheet.isVisible() and not button.active
    button.clicked.emit()
    assert sheet.is_open
    QTest.mouseClick(sheet, Qt.LeftButton, pos=QPoint(40, 300))                              # outside the sheet: away
    assert not sheet.isVisible()
    button.clicked.emit()
    QTest.mouseClick(sheet.panel, Qt.LeftButton, pos=sheet.panel.rect().center())            # inside it: stays
    assert sheet.is_open
    sheet.close_button.click()
    assert not sheet.isVisible() and not button.active

def test_the_keys_of_the_cover_do_not_reach_behind_the_open_sheet(window, qt_app, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from numerical_fundamentals.gui import style
    monkeypatch.setattr(style, "motion_allowed", lambda: False)
    opened = []
    window.cover.chapter_requested.disconnect(window.select_chapter)
    window.cover.chapter_requested.connect(opened.append)
    window.cover.toggle_about()
    QTest.keyClick(window.cover.about.close_button, Qt.Key_3)
    assert opened == [] and window.cover.about.is_open
    QTest.keyClick(window.cover.about.close_button, Qt.Key_Escape)
    QTest.keyClick(window.cover, Qt.Key_3)
    assert opened == [4]

def test_the_sheet_follows_the_language_and_opens_the_profile(window, qt_app, monkeypatch):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    asked = []
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda url: asked.append(url.toString()) or True))
    sheet = window.cover.about
    assert sheet.author_label.text() == "Developed by" and sheet.version.text().startswith("Version ")
    window.change_language("pt_BR")
    assert sheet.author_label.text() == "Desenvolvido por" and sheet.literature_label.text() == "Literatura principal"
    assert sheet.author_role.text().startswith("Especialista CAE na ESSS") and "Mestre em Engenharia Matemática" in sheet.author_note.text()
    assert window.cover.purpose.text() == "Um laboratório interativo de métodos numéricos"
    assert sheet.version.text().startswith("Versão ") and window.cover.about_button.toolTip().startswith("Sobre o projeto")
    sheet.link.click()
    assert asked == ["https://www.linkedin.com/in/cassio-murakami"] and isinstance(QUrl(asked[0]), QUrl)

def test_the_sheet_is_put_away_when_the_cover_is_left(window, qt_app):
    window.cover.toggle_about()
    qt_app.processEvents()
    assert window.cover.about.isVisible()
    window.cover.tiles[2].open()
    qt_app.processEvents()
    assert not window.cover.about.isVisible() and not window.cover.about_button.active
    window.show_cover()
    qt_app.processEvents()
    assert window.on_cover() and not window.cover.about.isVisible()

def test_the_sheet_arrives_as_a_spring_that_can_be_turned_back(window, qt_app, monkeypatch):
    from numerical_fundamentals.gui import style
    monkeypatch.setattr(style, "motion_allowed", lambda: True)
    sheet = window.cover.about
    sheet.present()
    sheet.reveal.snap(0.4)                                          # on its way in
    sheet.place()
    inside = sheet.panel.x()
    sheet.dismiss_softly()                                          # grabbed again: it goes on from where it is
    assert sheet.reveal.target == 0.0 and sheet.reveal.value == 0.4 and sheet.panel.x() == inside
    sheet.dismiss()
    assert sheet.reveal.value == 0.0 and not sheet.isVisible()
