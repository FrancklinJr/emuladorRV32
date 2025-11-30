Simulador RISC-V RV32I

Este documento descreve a implementação de um processador RISC-V RV32I de ciclo único, acompanhado de:

Memória principal (RAM)

Módulo de barramento (bus)

Memória Cache com política de mapeamento direto

Unidade de Gerenciamento de Memória (MMU)

CPU RV32I com interrupções externas

Sistema de entrada/saída (IO Device)

Pipeline de execução de instruções (ciclo único)

Suporte opcional a teclado de pausa/step/interrupção

Ferramentas de análise de performance (ciclos, CPI, cache hits/misses)


1. Organização Geral da Arquitetura

A arquitetura implementada segue o diagrama:

- A CPU executa instruções RISC-V RV32I a partir da memória.

- As requisições de leitura/escrita passam pela MMU, que gerencia:

	- Acesso à RAM

	- Acesso à Cache

	- Contagem de hits e misses

- A Cache atua como intermediária entre a CPU e a RAM.

- O Barramento (Bus) fornece abstração de leitura/escrita de bytes, halfwords e words.

- O IO Device monitora o teclado e atualiza sinais de interrupção.



2. Módulo CPU (cpu.py)

A CPU é implementada como um módulo de ciclo único, interpretando instruções RISC-V em formato de 32 bits:

Principais responsabilidades:

- Buscar instruções (fetch)

- Decodificar opcode, funct3, funct7, registradores e imediatos

- Executar instruções aritméticas, lógicas, desvios e memória

- Manipular PC e registradores x0–x31

- Controlar interrupções externas via teclado

- Pausar/continuar execução

- Executar passo-a-passo (modo step)

- Contabilizar ciclos e instruções para cálculo de CPI


Decodificação

São extraídos:

- opcode (bits 0–6)

- rd (7–11)

- funct3 (12–14)

- rs1 (15–19)

- rs2 (20–24)

- funct7 (25–31)

Além disso, a CPU implementa todas as formas de imediato:

- I-type

- S-type

- B-type

- U-type

- J-type


Formas de execução

Para cada opcode, há um bloco:

- LUI, AUIPC

- JAL, JALR

- BRANCH

- LOAD

- STORE

- OP_IMM

- OP

- SYSTEM (ECALL / EBREAK)

Cada instrução incrementa o contador de ciclos.


3. Interrupções externas

A CPU implementa um mecanismo de interrupção simples acionado pelo usuário:

Teclas de controle:
Tecla	Função
P	Pausar / continuar
N	Executar um único passo no modo pausado
Q	Gerar interrupção externa
ESC	Encerrar a execução

Funcionamento da interrupção

Quando o usuário aperta Q, acontece:

- A CPU salva o PC atual em ret_endereco

- Define interrupt_flag = True

- Força pc = 0x100 (endereço padrão do handler)

- O handler roda normalmente

- Quando encontra um ECALL, verifica:

	- Se há interrupção ativa → retorna ao endereço salvo

	- Caso contrário → finaliza programa

Essa lógica garante que o handler não interrompa o programa principal e não produza exceção de opcode.



4. Memória RAM (memoria.py)

A RAM é implementada como um bytearray contínuo.
Fornece operações:

- read_u8, read_u16, read_u32

- write_u8, write_u16, write_u32

- Carregamento de programa em formato little-endian

- Dump ASCII da memória (para debug visual)



5. Barramento (barramento.py)

O barramento atua como intermediário entre CPU e memória.
Ele implementa:

- Leitura/escrita genérica de 8, 16 e 32 bits

- Encaminhamento para RAM ou VRAM

- Suporte à integração com MMU e Cache



6. MMU (mmu.py)

A Memory Management Unit gerencia:

- Acesso à cache

- Contagem de cache hits e cache misses

- Encaminhamento para RAM caso a cache falhe

- Interface única para CPU interagir com a memória

A MMU implementa:

- read_u8 / u16 / u32
- write_u8 / u16 / u32


Para cada acesso verifica:

- Se o endereço está na cache

- Se deve carregar o bloco correspondente

- Se deve substituir uma linha

- Atualiza contadores de performance



7. Cache (cache.py)

A cache segue o modelo:

- 256 linhas

- 1 word por linha

- Tag + dados

Cada linha possui:

- valido

- tag

- dados (inteiro de 32 bits)

Política:

- Mapeamento direto (linha = endereço % 256)

- Substituição automática

- Write-through para simplificar

Contadores:

- hits

- misses

- Eficiência mostrada ao final:

Cache hits: X
Cache misses: Y
Eficiência: XX%



8. IO Device (io_device.py)

Dispositivo de E/S simples com:

- Buffer de teclado

- Método tick_io() chamado a cada ciclo

- Interface para CPU consultar interrupções ou teclas



9. Programa Principal (main.py)

O main.py:

- Instancia RAM

- Instancia MMU → com cache por dentro

- Instancia CPU

- Carrega o programa exemplo fornecido pelo professor

- Aciona CPU.run()

- Ao final, imprime:

	- Registradores

	- Memória

	- VRAM (se houver)

	- Ciclos, instruções e CPI

	- Eficiência da cache



10. Como executar
Requisitos
Python 3.x
Windows (por causa de msvcrt)

Instalar dependências

Este simulador utiliza a dependência keyboard, que precisa ser instalada com o comando:

pip install keyboard

Rodar o simulador (é necessário que seja executado pelo cmd devido ao msvcrt para controle do teclado):

python main.py



11. Controles durante a execução

Pressionar:

- P → Pausar/continuar

- N → Step (funciona apenas pausado)

- Q → Interrupção externa (salta para o endereço 0x100)

- ESC → Encerrar



12. Métricas de performance

O simulador calcula ao final:

- Ciclos totais
- Instruções executadas
- CPI = ciclos / instruções
- Cache hits
- Cache misses
- Eficiência %

13. Estrutura dos arquivos
/cpu.py           → processador
/memoria.py       → RAM
/cache.py         → Memória cache
/mmu.py           → Gerenciador de memória
/barramento.py    → acesso a memória
/io_device.py     → Teclado / interrupções
/main.py          → Loop principal e execução do programa
