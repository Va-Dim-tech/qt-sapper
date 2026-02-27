class Vec:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Vec(self.x + other.x, self.y + other.y)

    def set(self, x, y):
        self.x = x
        self.y = y

    def rotate(self, deg):
        if deg == 90:
            self.x, self.y = self.y, -self.x
            return

        if deg == -90:
            self.x, self.y = -self.y, self.x
            return
        self(self.x * cos(deg) - self.y * sin(deg),
             self.x * sin(deg) + self.y * cos(deg))

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y

    def __call__(self, x, y):
        self.x = x
        self.y = y