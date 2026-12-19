import numpy as np

from showme.cooking.observe import Hand, Holds, Obj
from showme.scene.contact import crop_box, cut, finger_choice, palm_choice
from showme.scene.hands import hand_from_points


def hand(x=100.0, y=200.0, s=40.0) -> np.ndarray:
    """21 landmarks of an upright right hand: wrist at (x, y), fingers up, about s px wrist to knuckles."""
    p = np.zeros((21, 2), np.float32)
    p[0] = (x, y)
    for i, dx in enumerate((-0.35, -0.6, -0.75, -0.85)):            # thumb, out to the left
        p[1 + i] = (x + dx * s, y - (0.3 + 0.25 * i) * s)
    for f, dx in enumerate((-0.3, -0.1, 0.1, 0.3)):                  # index .. pinky
        for j in range(4):
            p[5 + 4 * f + j] = (x + dx * s, y - (1.0 + 0.3 * j) * s)
    return p


def test_crop_box_is_a_square_round_the_hand():
    p = hand()
    b = crop_box(p, (360, 640, 3))
    assert abs((b[2] - b[0]) - (b[3] - b[1])) < 1e-3
    assert (p[:, 0] >= b[0]).all() and (p[:, 0] <= b[2]).all() and (p[:, 1] >= b[1]).all() and (p[:, 1] <= b[3]).all()
    assert cut(np.zeros((360, 640, 3), np.uint8), b).shape == (128, 128, 3)


def test_fingers_pick_the_held_thing_not_the_platter_under_the_hand():
    p = hand()
    knife = ("knife", (85.0, 120.0, 100.0, 170.0), 0.4)                # in the fingers
    platter = ("plate", (20.0, 60.0, 220.0, 260.0), 0.8)               # the whole hand lies over it
    assert finger_choice([knife, platter], p) == "knife"
    # a spoon (not a recipe object) in the hand: the old rule took the platter under the palm
    assert palm_choice([platter], hand_from_points(p)) == "plate"
    assert finger_choice([platter], p) is None


def test_a_plate_held_by_its_edge_is_held():
    p = hand()
    plate = ("plate", (60.0, 30.0, 260.0, 150.0), 0.8)                 # big, fingers on its lower edge
    assert finger_choice([plate], p) == "plate"


def test_holds_with_finger_contact():
    p = hand()
    objs = lambda: [Obj(1, "plate", (20.0, 60.0, 220.0, 260.0)), Obj(2, "salt", (300.0, 100.0, 330.0, 150.0))]
    h = Hand((100.0, 175.0), 40.0, grip=True, points=p)
    old, new = Holds(), Holds(fingers=True)
    assert old.update(objs(), [h], 0.0) == {1}      # gripping over the platter: "holding" it
    assert new.update(objs(), [h], 0.0) == set()     # nothing recipe-shaped in the fingers
    knife = Obj(3, "knife", (85.0, 120.0, 100.0, 170.0))
    assert Holds(fingers=True).update(objs() + [knife], [h], 0.0) == {3}
