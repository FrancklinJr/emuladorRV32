class IODevice:
    def __init__(self, vram):
        self.vram = vram
        self.ciclos = 0
        self.intervalo = 1

    def tick(self):
        self.ciclos += 1
        if self.ciclos % self.intervalo == 0:
            self.mostrar_vram()

    def mostrar_vram(self):
        print("Conteúdo da VRAM:")
        self.vram.dump_ascii(0, 64)