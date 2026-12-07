from PySide6 import QtWidgets, QtCore, QtGui
from shiboken6 import wrapInstance
import maya.OpenMayaUI as omui
import maya.cmds as cmds
import json
import os


CONTROL_FOLDER = "C:/Users/Jason Hollander/Documents/maya/2026/scripts/controls"


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class ControlWindow(QtWidgets.QDialog):
    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)
        self.setWindowTitle("Controls")

        self.control_list = QtWidgets.QListWidget()
        self.refresh_list()

        save_button = QtWidgets.QPushButton("Save")
        load_button = QtWidgets.QPushButton("Load")
        load_to_button = QtWidgets.QPushButton("Load To Selected")
        replace_button = QtWidgets.QPushButton("Replace")

        save_button.clicked.connect(self.save_and_refresh)
        load_button.clicked.connect(self.load_selected)
        load_to_button.clicked.connect(self.load_to_selected_button)
        replace_button.clicked.connect(self.replace_selected_button)

        color_label = QtWidgets.QLabel("Color")
        self.color_spin = QtWidgets.QSpinBox()
        self.color_spin.setRange(0, 31)
        self.color_spin.valueChanged.connect(set_color)

        color_layout = QtWidgets.QHBoxLayout()
        color_layout.addWidget(color_label)
        color_layout.addWidget(self.color_spin)

        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addWidget(save_button)
        button_layout.addWidget(load_button)
        button_layout.addWidget(load_to_button)
        button_layout.addWidget(replace_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.control_list)
        layout.addLayout(color_layout)
        layout.addLayout(button_layout)

    def refresh_list(self):
        self.control_list.clear()
        self.control_list.addItems(list_controls())

    def save_and_refresh(self):
        save_control()
        self.refresh_list()

    def load_selected(self):
        item = self.control_list.currentItem()
        if item:
            load_control(item.text())

    def load_to_selected_button(self):
        item = self.control_list.currentItem()
        if item:
            load_to_selected(item.text())

    def replace_selected_button(self):
        item = self.control_list.currentItem()
        if item:
            replace_control(item.text())


def list_controls():
    if not os.path.exists(CONTROL_FOLDER):
        return []
    files = os.listdir(CONTROL_FOLDER)
    return [os.path.splitext(f)[0] for f in files if f.endswith(".json")]


def save_control(name=None):
    sel = cmds.ls(selection=True)[0]
    shapes = cmds.listRelatives(sel, shapes=True, type="nurbsCurve")

    data = []
    for s in shapes:
        flat = cmds.xform(s + ".cv[*]", query=True, translation=True, objectSpace=True)
        points = [flat[i:i + 3] for i in range(0, len(flat), 3)]

        shape_info = {}
        shape_info["degree"] = cmds.getAttr(s + ".degree")
        shape_info["form"] = cmds.getAttr(s + ".form")
        shape_info["points"] = points
        data.append(shape_info)

    os.makedirs(CONTROL_FOLDER, exist_ok=True)
    path = os.path.join(CONTROL_FOLDER, (name or sel) + ".json")
    with open(path, "w") as f:
        json.dump(data, f)
    print("Saved:", path)


def load_control(name):
    path = os.path.join(CONTROL_FOLDER, name + ".json")
    with open(path, "r") as f:
        data = json.load(f)

    curves = []
    for s in data:
        pts = s["points"]
        if s["form"] == 2:
            pts = pts + pts[:s["degree"]]
            knots = list(range(len(pts) + s["degree"] - 1))
            crv = cmds.curve(degree=s["degree"], point=pts, periodic=True, knot=knots)
        else:
            crv = cmds.curve(degree=s["degree"], point=pts)
        curves.append(crv)

    control = curves[0]
    for extra in curves[1:]:
        shape = cmds.listRelatives(extra, shapes=True)[0]
        cmds.parent(shape, control, shape=True, relative=True)
        cmds.delete(extra)
    return cmds.rename(control, name)


def load_to_selected(name):
    targets = cmds.ls(selection=True)
    if not targets:
        cmds.warning("Select an object to load the control onto.")
        return

    for target in targets:
        short_name = target.split("|")[-1]
        con_name = short_name.replace("JNT", "CON")
        if con_name == short_name:
            con_name = short_name + "_CON"
        grp_name = con_name.replace("CON", "GRP")

        ctrl = load_control(name)
        ctrl = cmds.rename(ctrl, con_name)

        grp = cmds.group(ctrl, name=grp_name)
        cmds.matchTransform(grp, target, position=True, rotation=True)

        cmds.parentConstraint(ctrl, target, maintainOffset=True)

def replace_control(name):
    sel = cmds.ls(selection=True)
    grp = None
    jnt = None
    for obj in sel:
        short_name = obj.split("|")[-1]
        if "GRP" in short_name:
            grp = obj
        elif "JNT" in short_name or "ik" in short_name.lower():
            jnt = obj

    cmds.delete(grp)

    cmds.select(jnt)
    load_to_selected(name)


def set_color(index):
    sel = cmds.ls(selection=True)

    for obj in sel:
        shapes = cmds.listRelatives(obj, shapes=True) or []
        for s in shapes:
            cmds.setAttr(s + ".overrideEnabled", 1)
            cmds.setAttr(s + ".overrideColor", index)


window = ControlWindow()
window.show()