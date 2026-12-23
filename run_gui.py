
from magerless_app.interface.gui import MagerLessGUI

if __name__ == "__main__":

    app = MagerLessGUI()

    app.protocol(
        "WM_DELETE_WINDOW",
        app.on_closing
    )

    app.mainloop()