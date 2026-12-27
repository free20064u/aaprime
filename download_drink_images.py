import os
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

OUTPUT_DIR = Path("drink_images_png")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# Non-alcoholic beverage images retrieved from earlier batches
PRODUCTS = {
    # Water
    "belaqua_750ml": "https://belaqua.com.gh/wp-content/uploads/2022/04/750ML-PET-Bottle-scaled.png",
    "belaqua_500ml": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/_/1_12_6.jpg",
    "belaqua_active": "https://belaqua.com.gh/wp-content/uploads/2022/04/active-350.png",
    "awake_750ml": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/9/1/91623a.jpg",
    "awake_500ml": "https://awakewatergh.com/storage/2023/07/Awake-Bottle-500ml-Wet-Pet.png",
    "awake_330ml": "https://awakewatergh.com/storage/2023/07/Product-330ml.png",
    "verna_500ml": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/5/3/53304a.jpg",
    "verna_750ml_pack": "https://ghfruit.com/wp-content/uploads/2020/06/verna.jpg",
    "perla_500ml": "https://maxmartonline.com/images/thumbs/0008314_perla-mineral-water-500ml_510.jpeg",
    "perla_500ml_24pack": "https://tonaton.com/r/cGljdHVyZXMtZ2hhbmEuamlqaXN0YXRpYy5uZXQ/45234015_MzAwLTUzMy04NTgxM2I1NzliLTE.jpg",
    "peeva_water_750ml": "https://palacesuperstores.com/storage/products/603400091310.jpg",
    "peeva_water_500ml": "https://palacesuperstores.com/storage/products/603400091309.jpg",
    "nero_prime_750ml": "https://www.chopboxonline.com/wp-content/uploads/2024/05/NewBookImages-2024-05-09T133054.697.png",
    "nero_water_500ml": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/0/104804a.jpg",
    "slemfit_500ml": "https://ghfruit.com/wp-content/uploads/2023/01/Slemfit-500ml-water.jpg",
    # Energy Drinks
    "storm_small": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/3/131321a.jpg",
    "storm_big": "https://stormenergygh.com/storage/2023/09/new-storm-energy-bottles-for-Banner.png",
    "rush_energy": "https://aromajoes.com/wp-content/uploads/2021/01/Rush-Cans-.png",
    "five_star_energy": "https://www.chopboxonline.com/wp-content/uploads/2024/07/NewBookImages-2024-07-01T142405.282.png",
    # Soft Drinks, Juices & Malt
    "kiki_superstar_multifruit": "http://konzoom.shop/cdn/shop/files/140977.webp?v=1785425093",
    "kalypo": "https://kalyppo.com/wp-content/uploads/2026/03/IMG_20251119_080913-1024x647.jpg",
    "fruity": "https://www.drinksghana.com/web/image/product.template/571/image_1920?unique=2da37bc",
    "beta_malt": "https://accrabrewery.com.gh/wp-content/uploads/2022/06/beta-malt.png",
    "bel_cola": "https://www.maxmartonline.com/images/thumbs/0009490_bel-cola-350ml_510.png",
    "cassandra_apple": "https://twellium.com/wp-content/uploads/2023/12/casandra-bottle.png",
    "squeeze_orange": "https://capecoastmall.com/wp-content/uploads/2023/09/download-19.png",
    "squeeze_cocktail": "https://belbeverages.com/wp-content/uploads/2026/10/Bel-Squeeze-Cocktail-350ml-mock-up-1-scaled.png",
    "squeeze_grapes": "https://belbeverages.com/wp-content/uploads/2026/10/Bel-Squeeze-grape-350ml-mock-up-scaled.png",
    "bigoo_cola": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/5/151026a.jpg",
    "bigoo_orange": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/5/151030a.jpg",
    "bigoo_apple": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/5/151036.png",
    "bigoo_lemon": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/5/151037.png",
    "bigoo_grapes": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/5/151038a.jpg",
    "bigoo_lemonade": "https://maxmartonline.com/images/thumbs/0018678_bigoo-lemonade-drink-350ml_510.jpeg",
    "kaesar_apple": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/6/2/62260a.jpg",
    "five_star_malt": "https://palacesuperstores.com/storage/products/603400024509.jpg",
    "pukka": "https://ghfruit.com/wp-content/uploads/2023/01/PUKA-HEFRBAL-DRINK-16BOTTLES-.png",
    "peeva_orange": "https://palacesuperstores.com/storage/products/603400091313.jpg",
    "peeva_cola": "https://palacesuperstores.com/storage/products/603400091317.jpg",
    "peeva_tangy": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/u/n/untitled_design_-_2026-05-29t100918.986.png",
    "tropical": "https://www.maxmartonline.com/images/thumbs/0005439_tropical-splash-350ml_510.png",
    "rambo_citrus": "https://www.chopboxonline.com/wp-content/uploads/2024/04/NewBookImages-2024-04-05T164020.561.png",
    "multi_fruit_small": "https://www.sunmark.co.uk/wp-content/uploads/2022/06/pure-heaven-multifruit-juice.png",
    "multi_fruit_big": "https://pub-5cc1bd13fe0f42008172797788583889.r2.dev/products/1777254012611-121.jpg",
    # U-Fresh, Chocolate Malt & Dairy
    "ufresh_banana": "https://capecoastmall.com/wp-content/uploads/2023/09/IMG_20230906_124511-removebg-preview.png",
    "ufresh_pineapple": "https://images.openfoodfacts.org/images/products/603/400/021/0897/front_en.3.full.jpg",
    "ufresh_bottle_chocolate": "https://capecoastmall.com/wp-content/uploads/2025/01/ufresh-chocolate.png",
    "ufresh_cup_choco": "https://www.drinksghana.com/web/image/product.template/722/image_1024?unique=5dce8c7",
    "bel_chocolate_malt": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/1/0/101094a.jpg",
    "hi5_chocomalt": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/m/a/malt_choco_a.jpg",
    "dairy_one_soy_milk": "https://palacesuperstores.com/storage/products/603300088034.jpg",
    "dairy_one_choco_milk": "https://palacesuperstores.com/storage/products/603300088035.jpg",
    "dairy_one_lineup": "https://twellium.com/wp-content/uploads/2026/09/Dairy-One-Cover-Soy-Centre-1150x600.jpg",
    # Tampico
    "tampico_citrus_punch_1l": "https://ghfruit.com/wp-content/uploads/2021/04/20210408_175244.jpg",
    "tampico_citrus_punch_500ml": "https://melcom.com/media/catalog/product/cache/d0e1b0d5c74d14bfa9f7dd43ec52d082/6/5/65363a.jpg",
}

def download_and_convert(name: str, url: str) -> None:
    out_path = OUTPUT_DIR / f"{name}.png"
    if out_path.is_file():
        print(f"[SKIP] {out_path} already exists")
        return
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("RGBA")
        img.save(out_path, format="PNG", optimize=True)
        print(f"[OK] {out_path}")
    except Exception as exc:
        print(f"[FAILED] {name} ({url}): {exc}")

if __name__ == "__main__":
    print(f"Downloading {len(PRODUCTS)} non-alcoholic drink images to {OUTPUT_DIR}/ ...")
    for name, url in PRODUCTS.items():
        download_and_convert(name, url)
    print("Done.")
