from magerless_app import config
from magerless_app.interface.app import MagerLessApp

config.TIME_SCALE = 1.0

if __name__ == "__main__":
    MagerLessApp().run()
