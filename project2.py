from PySide6 import QtWidgets, QtCore, QtGui
from shiboken6 import wrapInstance
import maya.OpenMayaUI as omui
import maya.cmds as cmds
import json
import os



CONTROL_FOLDER = "C:/Users/Jason Hollander/Documents/maya/2026/scripts/controls"



#setup te gui when now that im ready to connect everything with there respective buttons and command 
#get a list form the specified control folder so i can save out controls and then load them in through selection

def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class ControlWindow(QtWidgets.QDialog):
    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)
        self.setWindowTitle("Controls")

        save_button = QtWidgets.QPushButton("Save")
        load_button = QtWidgets.QPushButton("Load")

        save_button.clicked.connect(lambda: save_control())
        load_button.clicked.connect(lambda: load_control("nurbsCircle1"))

        layout = QtWidgets.QHBoxLayout(self)
        layout.addWidget(save_button)
        layout.addWidget(load_button)


    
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
# rename to selected bone or control its being applied to 
    cmds.rename(control, "nurbsCurve")


# loads nurbsCircle1.json from the controls folder:
window = ControlWindow()
window.show()