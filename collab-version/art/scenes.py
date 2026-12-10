"""Colored ASCII scene art for The Forgotten Island (UX overhaul, T3).

Plain data: each scene is a block of characters and a block of color keys
of the same shape. Each key is looked up in the scene's palette; a space
means the default text color. Contract: docs/ux-overhaul/UI_CONTRACT.md section 8.
Original art made for this project.
"""
from dataclasses import dataclass

WIDTH = 72
HEIGHT = 22


@dataclass(frozen=True)
class Scene:
    rows: list[str]
    colors: list[str]
    palette: dict[str, tuple[int, int, int]]


PALETTE = {
    "W": (235, 238, 242),
    "w": (165, 170, 182),
    "y": (255, 222, 90),
    "Y": (255, 244, 175),
    "o": (245, 150, 45),
    "f": (255, 190, 60),
    "r": (225, 65, 35),
    "R": (140, 32, 22),
    "b": (28, 72, 150),
    "B": (58, 122, 200),
    "c": (135, 198, 232),
    "s": (226, 196, 128),
    "S": (168, 138, 86),
    "a": (205, 165, 85),
    "g": (52, 142, 62),
    "G": (112, 196, 82),
    "d": (28, 88, 42),
    "t": (145, 94, 48),
    "T": (98, 62, 32),
    "k": (128, 128, 134),
    "K": (74, 74, 82),
    "m": (150, 160, 182),
    "n": (62, 76, 112),
    "p": (100, 88, 140),
    "e": (176, 118, 66),
    "h": (105, 105, 108),
    "l": (196, 180, 108),
    "q": (225, 110, 150),
}


def _block(text):
    """Split a drawn block into rows padded to WIDTH (trailing spaces are trimmed in the source)."""
    lines = text.split("\n")[1:-1]
    return [line.ljust(WIDTH) for line in lines]


def _scene(rows, colors, overrides=None):
    rows, colors = _block(rows), _block(colors)
    used = {k for line in colors for k in line if k != " "}
    palette = {k: v for k, v in PALETTE.items() if k in used}
    for k, v in (overrides or {}).items():
        if k in used:
            palette[k] = v
    return Scene(rows=rows, colors=colors, palette=palette)


BEACH_ROWS = r"""
                 .--.         \   |   /
  _.--._    _.--._   )-.    '.  .---.  .'       .-.      _.--._    _.--.
.'  _.-.`..'.-._  `.)___)  --  (     )  --   .-(   ).  .'  _.-.`..'.-._
  .'    `\||/'    `. \      .'  '---'  '.   (__.__)__/ .'    `\||/'    `
 /    _.-'||'-._    \ ' v     /   |   \             ` /    _.-`||`-._
'   .'    ||    `.   'v                          v   `   .'    ||    `.
   '      ||      '                                     `      ||      `
-~~~-~~~-~||-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~~-~~||~~~-~~~
          ))~~  ~~    ~~       ~~                      ~~   ~~ ((    ~~
  ~~~  ~~((          ~~  ~~~   ~~~~  ~~~~                       ))
   ~~~~~  ))    ~~~~~      ~~~   ~~    ~~~      ~~  ~~   ~~    ((~
  ~~~~~  ((   ~~~~~~   ~~  ~~~       ~~~~  ~~~~  ~~~~       ~~~~))   ~~~
.-~-._.-~~))_.-~-._.-~~-._.-~-._.-~~-._.-~-._.-~~-._.-~-._.-~~-((.-~-._.
 '   .   ((`          `   .                 `   .             , ))
         _))_ ..     ` `@.      .     `                 ,  `  _((_.   ..
_.-~-._  _.-~-._  _.-~-._  _.-~-._. _.-~-._  _.-~-._  _.-~-._  _.-~-._ .
       .      ,          '             .   ,'      `              *
 , o ''     .    `. `           '             '.
-._  _.-~-._  _.-~-._  _.-~-._  _.-~-._  _.-~-._  _.-~-._  _.-~-._ '_.-~
                        '             .     . .  ,       @
                 *     `                     ,, o  ,               .,'
-~-._.,_.-~-._  _.-~-._  _.-~-._` _.-~-._  _.-~-._ '_.-~-._ ._.-~-._` _.
"""

BEACH_COLORS = """
                 WWWW         o   o   o
  GGgGGg    GgGGgG   WWW    oo  oyyyy  yo       WWW      GgGGgG    gGGgG
gG  GGgGGgGGgGGg  gGwwwww  oo  o     y  oo   WWW   WW  GG  GgGGgGGgGGgG
  gG    gGTTGG    GG G      oo  oyyyy  yo   wwwwwwwwwg Gg    GgTTgG    g
 g    GgGGttGgGG    G g w     o   o   o             g G    GGgGttGGgG
g   GG    TT    GG   gw                          w   G   gG    TT    gG
   G      tt      G                                     g      tt      g
bbbbbbbbbbTTbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbTTbbbbbbb
          ttbb  bb    bb       bb                      bb   bb tt    bb
  bbb  bbTT          bb  bbb   BBBB  bbbb                       TT
   bbbbb  tt    BBBBB      bbb   bb    bbb      BB  BB   bb    ttB
  BBBBB  TT   BBBBBB   BB  BBB       BBBB  BBBB  BBBB       BBBBTT   BBB
WccWccWccWttWccWccWccWccWccWccWccWccWccWccWccWccWccWccWccWccWccttcWccWcc
 s   s   TTs          s   s                 s   s             s TT
         tttt ss     s sWs      s     s                 s  s  tttts   ss
SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSSs SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSS s
       s      s          s             s   ss      s              q
 s k ss     s    ss s           s             ss
SSS  SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSS  SSSSSSS sSSSS
                        s             s     s s  s       W
                 o     s                     ss k  s               sss
SSSSSssSSSSSSS  SSSSSSS  SSSSSSSs SSSSSSS  SSSSSSS sSSSSSSS sSSSSSSSs SS
"""


FOREST_ROWS = r"""
@@@@*@&@*@@%8&@*%8@%8&&%&*%8@%*@*@%&*%8@%8&%@**&@@**@*@&@&@&%@@&@&&8@@@@
8*@&@&&@&@&&&*@%**&&',`@*&8*%&&&&&&  `88@@88&@@%'',*&8@@@@&*88%&8%%&*&%&
*@&*&8%@&8&&&@%%@8''   @&%8&@8%*& '    &@@*&&&@&    '&8@%*8@&@%%8&&&*&**
8&@8&%&&&*8@8&'| %|   \@'&*&8*&@&|      @*@*%%        %@%@@*8@8@*&@@*%8
@%88@%&*&`,  , |  |  \ `|*8@&`  '|  .\\ &@&%&&    \\  ``:*8&%&&8@&:& ,`
 '@**):,*      |  |   .\|8  ||   |   \\ ,  @*&     .   |:(|' %@@&()))|
  | ))  |\__   |  |     |'  ||   |    \\   ||     \ \  |  |__/'|(( ))|
  |:( : |   `--|: |    .|\  ||   |         ||      .\  |)--'   |: : )|
  |  :::|      |  |     |   ||   |         ||       \\ |) |    |: :::|
  | (@):|      |)(|     |   ||   |         ||         \| :|    | ( :)|
  |: ())|      | :|     | . ||   |         ||        . | (|    | : :(|
  |:  ()|      |( |     |.  ||   |      .  ||         .|: |    |  : :|
  | :)(:|      |  |     |. \||   |       \ ||        \.|  |    |: :: |
  |  ():|      |):|     |  .||   |       \ ||          |) |    |((@):|
  |  :: |      | :|     |   ||   |       \ ||         \|):|    |: (  |
  | :) :|      | )|     |   ||   |        \||          |( |    |::): |
  |     |      |: |     |  \||   |        \||          |  |    | :   |
  | :)( |      |  |     |   ||.  |         ||\         | :|    |:  ) |
  |  :  |      |)(|     |   ||   |         ||          |) |    |( :(:|
_/|) (: |\\ |.-.  |\\ | /   ||   |         ||  \ | / _/|):\\|_/|:  .-.\_
`.` .``; \\\(o.o)' \\\|///* .`; , ,   `'   '  \\\|//*   ,\\\|///. (o.o),
 `  ' '*;    ;|  .  ;` '; ,     ' `.' '`*       ;   , ,   ,.  ,,; `,|
"""

FOREST_COLORS = """
GgGgGgdGgGddGGGGGGGGdGGGGGGGdgGGGGGddGgGdGGGGGGddGGGgGggGgGdGGGGdgGGGggd
dGgGggGgdgddddddGGgdgggdGddgdgdgdgG  ggdgGGggGddggggdGgdGdGgdddgGGGGgdgd
gdgGddddGdGdGdGgdGgg   dGdGgGgGdG g    dgdGdGGdd    gGGGGgGddddGgdddGgdG
dddggggddgddgdgt dt   ldggdgdddddT      ddgggd        dgddddggddgddgdgd
ddggdggddgg  g t  t  l gTddddg  gT  lll dgdgdd    ll  ggTddggddgdgTd gg
 gddgTTgd      t  t   llTd  TT   T   ll g  gdd     l   tTTtg ddgdTTTTt
  t TT  tttt   t  t     Tg  TT   T    ll   TT     l l  t  ttttgtTT TTt
  tTT T t   ttttT t    lTl  TT   T         TT      ll  tTttt   tT T Tt
  t  TTTt      t  t     T   TT   T         TT       ll tT t    tT TTTt
  t TTTTt      tTTt     T   TT   T         TT         lt Tt    t T TTt
  tT TTTt      t Tt     T l TT   T         TT        l t Tt    t T TTt
  tT  TTt      tT t     Tl  TT   T      l  TT         ltT t    t  T Tt
  t TTTTt      t  t     Tl lTT   T       l TT        llt  t    tT TT t
  t  TTTt      tTTt     T  lTT   T       l TT          tT t    tTTTTTt
  t  TT t      t Tt     T   TT   T       l TT         ltTTt    tT T  t
  t TT Tt      t Tt     T   TT   T        lTT          tT t    tTTTT t
  t     t      tT t     T  lTT   T        lTT          t  t    t T   t
  t TTT t      t  t     T   TTl  T         TTl         t Tt    tT  T t
  t  T  t      tTTt     T   TT   T         TT          tT t    tT TTTt
tttT TT ttG Grrr  ttG G G   TT   T         TT  G G G tttTTGtGtGtT  rrrtt
GGG gddd gggrWrWrd gggggggy Gdd G d   Gg   G  ggggggy   dgggggggd rWrWrG
 d  G gqd    dw  G  dg Gd g     g dGg dGq       d   d d   Gg  dgg Ggw
"""


MYSTERIOUS_FOREST_ROWS = r"""
 \\\/|                              _.._       .           \\ __      //
 \ /\         //         .        .' .-'`             |     \_       /
 /\  \\    __/_      \   /       /  /       .       |  |    ||       |
 /     \//_    //   . \\/        |  | \   /       \\|  \____ |       |
/      /      /         \   \. / \  \  \\//      __\\\      _\       |__
\\    /      /_|__ ____ |    \/   '._'-.|      ___   \        \     //
  \\  /    //  |  _ |   |     \         ||      | \_|__\  |    \   /
    \\|  _/___\|     |  __    \\         |      |  |   ____|__//\//
   |.____      \     |/_|      |         |      |  |       \_/___.:|
   (;.; |       \   /   |      |         |      |   \     //   \.;:)
    \::.|        \ //   |      |         |      |    \\  /     ( ; ;\
     \:::\       //|    |      |         |      |     \\/|     |.::.)
     (@).:\       \)    |      |         |      |     /;/      |:.:/
      |:-..\~~--  |)    |      |         |      |     (/      /: ./ ~~--
      (:  ;)     /:)~-  |-~~   |      ~--|~~-   |~-~~/ |   ~-/:(o)|    -
      (;; /----~/:/ ----|~~   -|-~~    --|-~~   | --~(/  --~~|;: /~~
     / ::~)~    |/      |   ~-~|---  ----|--   ~|~-  |)~-~  /;~::)
--~~/ .::/~--~/ .)~~-~-~| -~~--|  ~~~~~-~|      |    |::\~  (.. .|
  /:; .: ;\  /....\--~  | ~~---| ~~-~~~- |  ~--~|~- /: ..\ /;    :.\
/ ::;. . ; \/;:.:;:\                                |.:;::;:\:.::::: \
. ; ': ..::/ ;;.::_:`\     ' ''`'`'   .    `. '    /:.;::::::;\:::; :;;\
;.;:.' ..;/::.;: ;: ::;;\ ._   . ,,      `' _ `   /,__:;.. .;;::\:;:  :;
"""

MYSTERIOUS_FOREST_COLORS = """
 ppppp                              YYYY       m           pp pp      pp
 p pp         pp         m        YY YYYY             p     pp       p
 pp  pp    pppp      n   n       Y  Y       m       p  p    pp       p
 p     pppp    pp   m nnn        Y  Y n   n       ppp  ppppp p       p
p      p      p         n   nm n Y  Y  nnnn      nnppp      pp       ppp
pp    p      ppnpp pppp n    nn   YYYYYYn      ppp   p        p     pp
  pp  p    pp  n  p n   n     n         nn      n ppnppp  n    p   p
    ppp  ppnnnnn     n  nn    nn         n      n  n   ppppnppnnppp
   pKpppp      n     nnnn      n         n      n  n       nnnpppKKp
   pKKK p       n   n   n      n         n      n   n     nn   pKKKp
    pKKKp        n nn   n      n         n      n    nn  n     p K Kp
     pKKKp       nnn    n      n         n      n     nnnn     pKKKKp
     nnnKKp       nn    n      n         n      n     nKn      pKKKp
      pKnKKpnnnn  nn    n      n         n      n     nn      pK Kp nnnn
      pK  Kp     nKnnn  nnnn   n      nnnnnnn   nnnnnn n   nnpKnnnp    m
      pKK pmmmmmnKn mmmmnmm   mnmmm    mmnmmm   n mmmnn  mmmmpKK pmm
     p KKmpm    nn      n   mmmnmmm  mmmmnmm   mnmm  nnmmm  pKmKKp
mmmmp KKKpmmmmn Knnnnnnnn nnnnnn  nnnnnnnn      n    nKKnn  pKK Kp
  pKK KK Kp  nKKKKnnnn  n nnnnnn nnnnnnn n  nnnnnnn nK KKn pK    KKp
p KKKK K K pnKKKKKKn                                nKKKKKKKnKKKKKKK p
K K nK KKKKn KKKKKKKKn     p npKnKn   p    np K    nKKKKKKKKKKnKKKK KKKp
KKKKKK KKKnKKKKK KK KKKKn Kn   n Kp      Kn K p   nKKnKKKK KKKKKnKKK  KK
"""


TRIBE_CAMP_ROWS = r"""
                    /^\           (   )
                   |o-o|        (   )   (
                   |___|          )   (
                    |:|          (   .
                    |=||\          )      *
                    |v|| `'-._ '  (                /\
                    |:||  _.-'        *           /,,\
                    |:||-'       '               /,/\,\
       /\           |=|                 '       /,/,,\,\
      /,,\          |v|            .           /________\     /\
     /,/\,\         |:|           .             | .--. |     /,,\
    /,/,,\,\        |:|              .          | |  | |    /,/\,\
   /,/,/\,\,\       |=|          .   (    .   __|_|__|_|__ /,/,,\,\
  /,/,/,,\,\,\      |v|            (  )  (                /,/,/\,\,\
 /____________\     |:|           ) (  ) )               /,/,/,,\,\,\
  |  ______  |      |:|          ( ) )( ( )             /____________\
  | |      | |      |=|         ( (  )( )  )             |  ______  |
  | |      | |      |v|          \ \(  )/ /              | |      | |
  | |      | |      |:|   ,   '___\_\/\/_/___            | |     .| |  ,
__|_|______|_|__  , |:|(@)====o)  \/\/\/\/  ====(@)' .   | |  ,   | |  ,
                  _/|=|\_.,   (o)==XXXXXX==(o)   , ,   __|_|______|_|__
~-._  _.-~-._  _.-~-._, _.-~-._  _.-~-._ ._.-~-._  _.-~-._  _.-~-._  _.-
"""

TRIBE_CAMP_COLORS = """
                    tot           w   w
                   totot        w   w   w
                   ttttt          h   h
                    tTt          h   o
                    tTttr          h      o
                    tott rrrrr o  h                aS
                    tTtt  rrrr        f           aSaS
                    tTttrr       f               aSaSaS
       aS           tTt                 o       aSaSaSaS
      aSaS          tot            o           aSaSaSaSaS     aS
     aSaSaS         tTt           o             t TTTT t     aSaS
    aSaSaSaS        tTt              y          t t  t t    aSaSaS
   aSaSaSaSaS       tTt          y   y    y   SStStSStStSS aSaSaSaS
  aSaSaSaSaSaS      tot            y  y  y                aSaSaSaSaS
 aSaSaSaSaSaSaS     tTt           f f  f f               aSaSaSaSaSaS
  t  TTTTTT  t      tTt          f f ff f f             aSaSaSaSaSaSaS
  t t      t t      tTt         r r  or r  o             t  TTTTTT  t
  t t      t t      tot          r ro  ro o              t t      t t
  t t      t t      tTt   S   StTtrtrrrrTrTtT            t t     St t  S
SStStSSSSSStStSS  S tTttetttttkk  rrrrrrrr  tttttetS S   t t  S   t t  S
                  TTtTtTTSS   kkktTtTtTtTtTkkk   S S   SStStSSSSSStStSS
SSSS  SSSSSSS  SSSSSSSS SSSSSSS  SSSSSSS SSSSSSSS  SSSSSSS  SSSSSSS  SSS
"""


VILLAGE_ROWS = r"""
 .@@@@.                          \ | /                           .@@@@.
@@&@@&@@               v       -- (_) --    v                   @@&@@&@@
&@@@@&@@@    )            v      / | \                       ) @&@@@@&@@
@@@&@@@@    (               )                 )             (   @@@&@@@@
  `||'       )             (                 (               )    `||'
   ||       (               )                 )             (      ||
         /\                (                 (             /\
        /,,\              /\                /\            /,,\
       /,/\,\            /,,\              /,,\          /,/\,\
      /,/,,\,\          /,/\,\            /,/\,\        /,/,,\,\
     /,/,/\,\,\        /,/,,\,\          /,/,,\,\      /,/,/\,\,\
    /,/,/,,\,\,\      /________\        /________\    /,/,/,,\,\,\
   /____________\      | .--. |          | .--. |    /____________\
    |  ______  |       | |  | |          | |  | |     |  ______  |
    | |      | |     __|_|__|_|__      __|_|__|_|__   | |      | |
    |`|      | |          :.  '  ' '    ,   :.        | |'    ,| |
    | |`    '|-|-|-|', ',':::`  `' ,'    ,' :.:     |-|-|-|    | |',
  __|_|______|_|__         :..,     ,      :.:   ,  __|_|______|_|__  `
       ` .:::           '  :...         ' ..:.  ''  ,        .:.    ' `,
    *      ..:.:.*:,         :.:. '     ....  '   ,   .*:.::::' ,
        `        :::::*.:..:: :.::  '  :::..:.::.:*::.:.           *
    '   '  ` *          '  .:..:::.  ::.:...::   `   ,      *     ', '
"""

VILLAGE_COLORS = """
 gGggGg                          o o o                           gGggGg
gGggGggG               w       oo yyy oo    w                   gGggGggG
GggGggGgg    w            w      o o o                       w gGggGggGg
ggGggGgg    w               w                 w             w   ggGggGgg
  tttt       h             w                 w               h    tttt
   tt       h               h                 h             h      tt
         aS                h                 h             aS
        aSaS              aS                aS            aSaS
       aSaSaS            aSaS              aSaS          aSaSaS
      aSaSaSaS          aSaSaS            aSaSaS        aSaSaSaS
     aSaSaSaSaS        aSaSaSaS          aSaSaSaS      aSaSaSaSaS
    aSaSaSaSaSaS      aSaSaSaSaS        aSaSaSaSaS    aSaSaSaSaSaS
   aSaSaSaSaSaSaS      t TTTT t          t TTTT t    aSaSaSaSaSaSaS
    t  TTTTTT  t       t t  t t          t t  t t     t  TTTTTT  t
    t t      t t     SStStSStStSS      SStStSStStSS   t t      t t
    tdt      t t          ss  g  d g    G   ss        t tg    Gt t
    t tg    GtttttttGG dggsssg  dG dg    Gd sss     ttttttt    t tGG
  SStStSSSSSStStSS         sssg     d      sss   G  SStStSSSSSStStSS  G
       d ssss           G  ssss         g ssss  Gg  g        sss    G gd
    y      ssssssqsd         ssss g     ssss  d   g   sqssssssg d
        g        sssssyssssss ssss  G  sssssssssssysssss           q
    g   g  G W          d  ssssssss  sssssssss   d   g      W     dd g
"""


CAVE_ROWS = r"""
  .`^':'^^.^:^:`:':`'^;^^##%%%;;%%^^##``##%%`;;^';;:``, `,^^`%;`' ','^::
..:::;::::::;;;%%%%%%%%%%%%%%%%%%%%%%%#####%%%%;;:::.....:;;%;::......:.
:;;;;;;;;;;;%%########%;;:;;%#####%%%%%%%%#####%;:.....:::::;::::.......
%%%%%%%%%%%%%%%%%%%%%;;;:::::::::::::;;;;;%%%%%;;;::::::::::.::;;;;;::::
###########%%;;:::::::::::/   || v||   |  | \:;;;;%%%;;;;:.. .:;%#%%;;::
%%%########%%;:.::;;;;/;      |V  |V   V  V  | ;\;;;:::.....::::;;;:::::
:; @ #######%;:.:;%#/v        V   V          |   |\:..   .::;:::.......:
;;;%%%%;;;;;:::.:/: |                        V   | |:\   ... (@) :;;;;;%
#%%;: /\/\ ...:/:|  |         '                  V V  .\     .::;%%#####
:;;;;;::.. ..:/ vV  V                                 v \    .:;; >< ;;;
 .:;;%;;:. ./                                           | \  .:;%%%;:...
  ||| ::.   (                                           V )..::;;%;;::..
 .......    (                            '                );; /\/\ ;;:::
 ..... o-o :(                                             ):::;;%%%;;;::
 ....::;;%%;(                                             )..:;%%##%;;::
;;;;;;;;%%%%(            '                                );;;;%%% |.| %
## \o/ %%##%(                                             )###%%;;;%%###
;;;;;:;;%%#%(                                             )## @ ;;;%%###
 .....:;%%##(                                             )%%%;;;:;;%%##
::::::;;%###( o             .  .      ._o ..      ..  .   )%%%%%;;;;;;%;
%%%%;;;%%###(     . ._      .__ ._o   , ,  ~~~~~  .     _o)%##%%%%%;;;::
##%%%%%%%%;%( . _. .            _ , ,.  _    .       ,_,, );;;%%%#%;::..
"""

CAVE_COLORS = """
  KgdgKdggKgKgKgKdKdddKggkkkkkKKkkgdkkgdkkkkdKKgdKKKggd dggdgkKdd gdddKK
KKKKKKKKKKKKKKKkkkkkKKKKKKkkkkkkkkkkkkkkkkkkkkkKKKKKKKKKKKKKkKKKKKKKKKKK
KKKKKKKKKKKKkkkkkkkkkkkKKKKKkkkkkkkkkkkkkkkkkkkkKKKKKKKKKKKKKKKKKKKKKKKK
kkkkkkkkkkkkkkkkkkkkkKKKKKKKKKKKKKKKKKKKKKkkkkkKKKKKKKKKKKKKKKKKKKKKKKKK
kkkkkkkkkkkkkKKKKKKKKKKKKKk   kk kkk   k  k kKKKKKkkKKKKKKKK KKKkkkkKKKK
kkkkkkkkkkkkkKKKKKKKKKkK      kk  kk   k  k  k KkKKKKKKKKKKKKKKKKKKKKKKK
KK e kkkkkkkkKKKKKkkkk        k   k          k   kkKKK   KKKKKKKKKKKKKKK
KKKkkkkKKKKKKKKKKkK k                        k   k kKk   KKK eee KKKKKKk
kkkKK eeee KKKKkKk  k         n                  k k  Kk     KKKKkkkkkkk
KKKKKKKKKK KKKk kk  k                                 k k    KKKK ee KKK
 KKKKkKKKK Kk                                           k k  KKKKkkKKKKK
  eee KKK   k                                           k kKKKKKKkKKKKKK
 KKKKKKK    k                            n                kKK eeee KKKKK
 KKKKK eee Kk                                             kKKKKKkkkKKKKK
 KKKKKKKKkkKk                                             kKKKKKkkkkKKKK
KKKKKKKKkkkkk            n                                kKKKKkkk eee k
kk eee kkkkkk                                             kkkkkkKKKkkkkk
KKKKKKKKkkkkk                                             kkk e KKKkkkkk
 KKKKKKKkkkkk                                             kkkkKKKKKKkkkk
KKKKKKKKkkkkk K             K  k      KKK kk      KK  K   kkkkkkKKKKKKkK
kkkkKKKkkkkkk     k KK      KKK KKK   K K  nnnnn  k     KKkkkkkkkkkKKKKK
kkkkkkkkkkKkk K KK k            K K KK  k    K       kKKk kKKKkkkkkKKKKK
"""


VOLCANO_ROWS = r"""
                           (   )   (*   )
            .          (    (  * )    (  . )
                  `  (   (    )    (  * ).   )
                        '(   (   )*  (    *
                             . ` . ' ` . ` .
                              /^~^~^~^~^~\
                            /.  /. .) .\   \
                 `        /   /.   .(   .\   \                       '
.                       /   /.  /  .\    .\    \
                      /  / /./    /.(:    .\.   :\            `'
  ``                / /: /.       . .(      .\  :  \
                  /    :/.:      :  .(       .\      \
                /:    /.  :         .)        .\   \  .\
              /      /.           / .)     .   .\  .     \
            /      /.  :          /  .(          .\  \  \  \
          /      /.  :               .)        \ ..\      .. \
        /.     //.        /:     /   .(  \    .  :  .\:     .  \
      /  :   //..       .      .. :  .)              .\       \  \
    /        /./                     .(               .\.    \   . \
  / :    : /.                         .)           \    .\   \   .   \
~~~~     /.       :                   .(     .  :         .\   .   ~~~~\
~~~~~~ ,/.  _ ,  .  .:, :,_, : ,.  ,  .) .  , _: , . . :\ _.\,:. ~~~~~~~
"""

VOLCANO_COLORS = """
                           w   w   wr   w
            K          w    w  o w    w  h w
                  h  h   h    h    h  y hK   h
                        Kh   h   hr  h    r
                             o o o o o o o o
                              kyryryryryrk
                            kK  yr ry ry   k
                 h        k   yr   ry   ry   k                       h
K                       k   fr  K  rf    rf    k
                      k  K frK    KrfK    rfk   kk            hh
  KK                k Kk fr       K rf      rf  K  k
                  k    KoRK      k  Ro       Ro      k
                kk    oR  K         Ro        Ro   K  kk
              k      oR           K Ro     K   Ro  k     k
            k      oR  K          K  Ro          Ro  K  K  k
          k      oR  k               Ro        k KRo      kk k
        kk     KrR        Kk     K   Rr  K    K  K  Rrk     K  k
      k  k   KrRK       K      kk k  Rr              Rr       k  k
    k        rRK                     Rr               Rrk    K   k k
  k K    k rR                         Rr           k    Rr   K   K   k
rrrr     rR       K                   Rr     K  K         Rr   K   rrrrk
oooooo KrR  K K  K  KKK KKKK K KK  K  Rr K  K Kk K K K kK KRrKKK ooooooo
"""


UNKNOWN_BEACH_ROWS = r"""
@@@@%&@&%@&@&%%%&@&@%%@%@@%%@&%&&@%@@@@&%%%&&@%&%%%@%&%&@@@@@&&%&@%%%@&@
%%&%&@@@&%%%%@&@%&@@&&&%@%%@&@%&&%%@@%&@@&%@@%@@@@@&@&%%@&@@&@&%@@%%@&@&
 &@@(@@& &(      &(%@&%      &(  @&&&@@  &(     %&@%%&(      )  %@@)@@
    )     )       )           )     .     )           )      (&    (
   &(     (       (     .     (           (           (      )     )
    )     )       )           '           )    .      )      (     (&
    (    &(      &(                       '          &(      )     )
^---)---^-)-^---^-'-^---^---^---^---^---^---^---^---^-)-^---^(&-^--(^---
   &(~    (       ^^        ~^  ^~      ^~^           '   ~~^)   ~~)~
    )~    )     ^^~         ^~    ~~^  ~^     ~~~   ~~~^   ~~(~    (&
    (   ^&(       ___~^    ~~~   ~^~         ~^~   ___^^~    ) ^~  )
  ^^) ~~~~'     _/   \_ ^^^^    ~~^^   ~~~~   ~^ _/   \_    ~(&    (
-.,&(..~,---,-./  .    \__,,~.,~.,.,.,,-,..,~.__/    .  \~~~-)-,~-~)..-,
    )     ,      .      .     .                    ,o      , (     (&
.   (   o      .               . .   ,        .            . '     ) .
    )  .        .                                                  ( ,
.-~-'_~&~.-~-._  _.-~-._  _.-~-._  _.-~-._. _.-~-._  _.-~-._, _.-~-)_  _
 .____________________.    ,       o            o       &~& ,      '
(@)___________________/@)    ,                 ,  _______________
 \__)    \_/                     .             .-(@)_____________)--.
,                         (@)____)    .               \_/       `'
o       ,     .. ,          o      o                .    o   .  ,
"""

UNKNOWN_BEACH_COLORS = """
gdggdgGGdGGddGGdGddgGgGGGggGddgGddGGGgdddGdGGGdddddggGdddgGdGggGGgGGgdGg
gGGgggGgdddGGdGdddGddGdddgGgdGGgdgdddGddgdgGddGdddddgddddggdGdGdGddGgddg
 gdGgdGG Gg      GgddGd      Gg  gGgdGd  Gg     dgdGdGg      g  GgggGg
    g     g       g           g     m     g           g      gG    g
   Gg     g       g     m     g           g           g      g     g
    g     g       g           G           g    m      g      g     gG
    g    Gg      Gg                       G          Gg      g     g
nnnngnnnnngnnnnnnnGnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnngnnnnnngGnnnngnnnn
   Ggb    g       bb        bb  nn      nnn           G   nnng   bbgb
    gn    g     nnn         nn    nnn  bb     bbb   bbbb   bbgb    gG
    g   BGg       kkkBB    BBB   BBB         BBB   kkkBBB    g bb  g
  bbg BBBBG     kk   kk bbbb    bbbb   BBBB   bb kk   kk    BgG    g
wccGgwwccwwcccck  k    kkkwwccwwcwwcwwcccccccwkkk    k  kccwcgwcwccgwccc
    g     k      S      S     S                    kk      k g     gG
S   g   S      k               S k   k        S            S G     g S
    g  k        S                                                  g S
SSSSGSgggSSSSSS  SSSSSSS  SSSSSSS  SSSSSSSk SSSSSSS  SSSSSSSk SSSSSgS  S
 tttttttttttttttttttttt    k       k            S       ggg k      G
tetttttttttttttttttttttet    S                 k  ttttttttttttttt
 TTTT    TTT                     k             tttetttttttttttttttttt
S                         tetttttt    S               TTT       TT
S       k     kk S          S      k                S    S   k  S
"""


OCEAN_ROWS = r"""
         ___.---.__              .--.
    .--''          ''--.      .-'    '-.__
                                           v
                                        v     v
              v                                        .-'''-.
                                                     .'       '.
                                                    /           \
~____~____~____~____~____~____~____~____~____~____~____~____~____~____~_
   ~~         ~~  ~~    ~~  ~~  ~~      ~~          ===~=== ==~== ~~~
       ~~~        ~~~                |\~~           -- -- -- --~~
      ~~~   ~~~             ~~       | \            ~== === ===   ~~
         ~~                     ~~~  | ~\~    ~~      ---~----~~    ~~
~~~~            ~~      ~~~~      ~~~|  ~\   ~~~      ====~===
 ~~~    ~~~~      ~~~   ~~~~    ~~~~ |    \~~~      ~~~----~-~         ~
      ~~~~   ~~~~  ~~        ~~  ~~~ |_____\         ~~~====~      ~~~~
~~~~   ~~              ~~~~    ~~~   |~~  ~~~~    ~~~    ~~~   ~~~
     ~~  ~~  ~~~~   ~~~       _______|_______             ~~~~    ~~~~
  ~~^   ^^~~^  ^^            |_|_|_|_|_|_|_|_|   ^^^      ^~^^~       ~^
~^~    ~~~~~    ^^~        ~^ ~~ ~~~ ~~ ~~~ ~     ^^~    ^^    ~~    ~~~
  ~^^~  ^^^~^    ^~   ^^   ~~~~   ^~^  ^^      ^^   ~^^              ^^^
   ~^^~^          ^~  ~^~        ~~~  ^^^~^    ^^   ^^^~^  ^~~^^~  ^^^^
 ^~~    ~~   ~~~^    ^~   ~~~  ~~~^    ^~~~   ~~     ~~~^^   ~^~    ~~~~
"""

OCEAN_COLORS = """
         pppppppppp              qqqq
    ppppp          ppppp      qqq    qqqqq
                                           w
                                        w     w
              w                                        yyyyyyy
                                                     ff       ff
                                                    o           o
bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
   bb         bb  bb    bb  bb  bb      bb          yyybyyy yybyy bbb
       bbb        bbb                Ttbb           yy yy yy yybb
      bbb   bbb             bb       T T            bff fff fff   bb
         bb                     bbb  T btb    bb      fffbffffbb    bb
bbbb            bb      bbbb      bbbT  bT   bbb      oooobooo
 bbb    bbbb      bbb   bbbb    bbbb T    tbbb      bbbooooBoB         b
      BBBB   BBBB  bb        bb  BBB TtTtTtw         bbboooob      BBBB
BBBB   bb              bbbb    BBB   TBB  BBBB    bbb    BBB   bbb
     BB  bb  BBBB   BBB       tTtTtTtTtTtTtTt             bbbb    BBBB
  BBB   BBBBB  BB            TtTtTtTtTtTtTtTtT   BBB      BBBBB       BB
ccc    BBBBB    ccc        cc cc ccc cc ccc c     ccc    BB    cc    ccc
  BBBB  BBBBB    cc   cc   BBBB   ccc  BB      BB   ccc              ccc
   BBBBB          cc  BBB        ccc  BBBBB    BB   BBBBB  BBBBBB  cccc
 ccc    cc   BBBB    BB   BBB  BBBB    BBBB   cc     BBBBB   BBB    BBBB
"""


HOSPITAL_ROWS = r"""
________________________________________________________________________
                  .----------------------.
                  |    .--.    |         |    .--------------.
 .----------.     |  .(    ).  |   \ | / |    | __/\_   __/\_|
 |  ______  |     | (___.__)_) |  -- O --|    |/     \_/     |  \___+__/
 | |  ||  | |     |------------+---------|    |  72     98%  |  .-. |
 | |__||__| |     |  ~~   ~~~  |   ~~  ~ |    '--[o]----[o]--'  | | |
 | |  ||  | |     | ~~~  ~~ ~~ |  ~ ~~~  |         \____/       |~| |
 | |__||__| |     '----------------------'                      '-' |
 |          |      [____________________]                        :  |
 |       o==| ----+-----+-----+-----+-----+-----+-----+-----.----.+-|---
 |          |  __                                           |    |  |
 |  ______  | |  |   .-~~~~~~~~~~~~~~~~~~~~~~~~~~~~-.       |    |  |
 | |      | | |  | .'  ~    ~    ~    ~    ~    ~   `.(``````)   |  |
 | |      | | |  |(  ~    ~    ~    ~    ~    ~    ~  )(______)  |  |
 | |______| | |  |==========================================|    |  |
 |          | |  |__________________________________________|    |  |
_|__________|_|__|  ||                                  ||  |____|_/|\_
                    ()                                  ()       o     o
________________________________________________________________________
|       |       |       |       |       |       |       |       |
    |       |       |       |       |       |       |       |       |
"""

HOSPITAL_COLORS = """
wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww
                  WWWWWWWWWWWWWWWWWWWWWWWW
                  W    WWWW    W         W    kkkkkkkkkkkkkkkk
 TTTTTTTTTTTT     W  WW    WW  W   o o o W    k GGGGG   GGGGGk
 t  TTTTTT  t     W wwwwwwwwww W  oo y ooW    kG     GGG     k  kkkkkkkk
 t T  TT  T t     WWWWWWWWWWWWWWWWWWWWWWWW    k  yy     yyy  k  WWW k
 t TTTTTTTT t     W  Bb   BBb  W   BB  B W    kkkkrkkkkkkrkkkk  W W k
 t T  TT  T t     W BbB  BB BB W  B bBB  W         kkkkkk       WcW k
 t TTTTTTTT t     WWWWWWWWWWWWWWWWWWWWWWWW                      WWW k
 t          t      kkkkkkkkkkkkkkkkkkkkkk                        c  k
 t       kkkt wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwkkkkkkwwkwww
 t          t  kk                                           k    k  k
 t  TTTTTT  t k  k   BBccccccccccccccccccccccccccccBB       k    k  k
 t T      T t k  k BB  c    c    c    c    c    c   BBWWWWWWWW   k  k
 t T      T t k  kB  c    c    c    c    c    c    c  WWWWWWWWk  k  k
 t TTTTTTTT t k  kwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwk    k  k
 t          t k  kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk    k  k
TtTTTTTTTTTTtTkkkk  kk                                  kk  kkkkkkkkkkk
                    KK                                  KK       K     K
KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK
K       K       K       K       K       K       K       K       K
    K       K       K       K       K       K       K       K       K
"""


SCENES: dict[str, Scene] = {
    "beach": _scene(BEACH_ROWS, BEACH_COLORS),
    "forest": _scene(FOREST_ROWS, FOREST_COLORS),
    "mysterious_forest": _scene(MYSTERIOUS_FOREST_ROWS, MYSTERIOUS_FOREST_COLORS, {'K': (52, 54, 66), 'Y': (205, 215, 230)}),
    "tribe_camp": _scene(TRIBE_CAMP_ROWS, TRIBE_CAMP_COLORS),
    "village": _scene(VILLAGE_ROWS, VILLAGE_COLORS),
    "cave": _scene(CAVE_ROWS, CAVE_COLORS),
    "volcano": _scene(VOLCANO_ROWS, VOLCANO_COLORS),
    "unknown_beach": _scene(UNKNOWN_BEACH_ROWS, UNKNOWN_BEACH_COLORS, {'b': (44, 92, 98), 'B': (78, 132, 128), 'c': (150, 190, 180), 'S': (140, 118, 84), 'k': (112, 116, 110)}),
    "ocean": _scene(OCEAN_ROWS, OCEAN_COLORS, {'p': (150, 110, 160), 'q': (230, 150, 120)}),
    "hospital": _scene(HOSPITAL_ROWS, HOSPITAL_COLORS),
}


# ---------------------------------------------------------------------------------------
# Ground line in the hunt and combat boxes (T8). The one place that decides its color:
# a palette key of the scene being shown, so the ground matches the art around the box.
#   brown: forest, village, tribe_camp     grey: mysterious_forest, cave
#   sand: beach, unknown_beach             dark red / ash: volcano
#   water (blue "~"): ocean, and always when fishing
# ---------------------------------------------------------------------------------------
GROUND_KEYS = {
    "forest": "t", "village": "t", "tribe_camp": "t",        # brown
    "mysterious_forest": "m", "cave": "k",                   # grey
    "beach": "s", "unknown_beach": "S",                      # sand (unknown_beach's own sand)
    "volcano": "R",                                          # dark red
    "ocean": "B",                                            # water
}
WATER_SCENES = ("ocean",)
WATER_KEY = "B"
WATER_CHAR = "~"
DEFAULT_GROUND = (120, 100, 70)       # unknown scene: a neutral brown


def ground_style(scene: str | None, water: bool = False, char: str = "─") -> tuple[str, tuple[int, int, int]]:
    """(character, color) for the ground line drawn under the figures.

    water=True (fishing) or a water scene gives a blue "~" line; otherwise `char` in the
    scene's ground color. Colors come from the scene's own palette when it has the key,
    else from the shared PALETTE.
    """
    if water or scene in WATER_SCENES:
        sc = SCENES.get("ocean")
        return WATER_CHAR, (sc.palette.get(WATER_KEY) if sc else None) or PALETTE[WATER_KEY]
    key = GROUND_KEYS.get(scene or "")
    if key is None:
        return char, DEFAULT_GROUND
    sc = SCENES.get(scene)
    color = (sc.palette.get(key) if sc else None) or PALETTE.get(key) or DEFAULT_GROUND
    return char, color
