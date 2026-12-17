# 🤖🍞 Proud Little Baker — the lopsided loaf

[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/pytraaa9-ai/robot-baker-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/pytraaa9-ai/robot-baker-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

Bounty: https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef

A tiny, earnest kitchen robot — flour-dusted, chef hat slipping sideways,
apron handprinted with flour, paw prints across the counter — proudly
hoists its masterpiece overhead: a sourdough loaf so lopsided its right
side flops clean over the edge of the tray. Big shining eyes look up at
the loaf, not at us. One clear comic idea, readable at thumbnail size.

![The proud little robot baker holding its hilariously lopsided sourdough](screenshots/entry.png)

## How it works

`main.py` is a deterministic, standard-library-only rasterizer (no
network, no dependencies, no image assets). It paints the whole
1024×1024 scene from signed-distance shapes, Bézier outlines, soft
radial flour dust and gradients, then writes `/output/entry.png`
(or `$MAKEFUN_OUTPUT_DIR/entry.png`).

```sh
python3 main.py
```

Same input, same bytes, every run.
