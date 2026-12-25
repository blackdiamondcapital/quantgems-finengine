from sitemap import build_sitemap_xml


def test_sitemap_includes_hubs_and_stock_paths():
    xml = build_sitemap_xml("https://fs.quantgems.com", ["2330", "2317", "2330"], today="2026-12-25")
    assert xml.count("<url>") == 5
    assert "<loc>https://fs.quantgems.com/</loc>" in xml
    assert "<loc>https://fs.quantgems.com/financial-statements</loc>" in xml
    assert "<loc>https://fs.quantgems.com/financial-screener</loc>" in xml
    assert "<loc>https://fs.quantgems.com/stock/2330</loc>" in xml
    assert "<loc>https://fs.quantgems.com/stock/2317</loc>" in xml
    assert xml.count("/stock/2330") == 1
