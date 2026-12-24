"""Menus: the system's own where possible, Qt's otherwise."""
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QMenu, QWidget

from petapp.platform import system
from petapp.platform.base import Item


def show_menu(parent: QWidget, items: list[Item], at: QPoint) -> None:
    if system.popup(items, at.x(), at.y()):
        return
    menu = QMenu(parent)
    fill(menu, items)
    picked = menu.exec(at)
    menu.deleteLater()
    if picked and picked.data():
        picked.data().action()


def fill(menu: QMenu, items) -> None:
    for item in items:
        if item.more:
            fill(menu.addMenu(item.text), item.more)
        elif not item.text:
            menu.addSeparator()
        elif item.action is None:
            menu.addSection(item.text)
        else:
            line = menu.addAction(item.text)
            line.setCheckable(item.ticked)
            line.setChecked(item.ticked)
            line.setData(item)
