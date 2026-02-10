import io

from PIL import Image

from scripts.escpos_print_png import bits_to_escpos_stripes, image_to_mono_bits


def test_image_to_mono_bits_basic_threshold():
    # 2x1 image: left black (0), right white (255)
    img = Image.new("L", (2, 1))
    img.putpixel((0, 0), 0)
    img.putpixel((1, 0), 255)

    bits = image_to_mono_bits(img.convert("RGB"), threshold=128)
    assert bits == [[1, 0]]


def test_bits_to_stripes_packs_vertical_bits():
    # 1 column, 8 rows: set top and bottom pixels
    bits = [[0] for _ in range(8)]
    bits[0][0] = 1  # top
    bits[7][0] = 1  # bottom

    stripes = bits_to_escpos_stripes(bits, dense=False)
    assert len(stripes) == 1
    stripe = stripes[0]

    assert stripe.m == 0
    assert stripe.nL == 1
    assert stripe.nH == 0
    # MSB is top. Expect 10000001
    assert stripe.data == bytes([0b10000001])


def test_bits_to_stripes_handles_non_multiple_of_8_height():
    # Height 9 should produce 2 stripes
    bits = [[0, 1] for _ in range(9)]
    stripes = bits_to_escpos_stripes(bits, dense=True)
    assert len(stripes) == 2
    assert stripes[0].m == 1
    assert stripes[0].nL == 2
    assert stripes[1].nL == 2
