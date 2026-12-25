"""从交易描述里认出城市，并投影到世界地图上。"""
import csv
import math
import re
from pathlib import Path

from .lang import L

HERE = Path(__file__).parent
STATES = dict(p.split(":") for p in """AL:阿拉巴马州 AZ:亚利桑那州 AR:阿肯色州 CA:加利福尼亚州 CO:科罗拉多州 CT:康涅狄格州 DE:特拉华州 DC:华盛顿特区
FL:佛罗里达州 GA:佐治亚州 ID:爱达荷州 IL:伊利诺伊州 IN:印第安纳州 IA:艾奥瓦州 KS:堪萨斯州 KY:肯塔基州 LA:路易斯安那州 ME:缅因州 MD:马里兰州
MA:马萨诸塞州 MI:密歇根州 MN:明尼苏达州 MS:密西西比州 MO:密苏里州 MT:蒙大拿州 NE:内布拉斯加州 NV:内华达州 NH:新罕布什尔州 NJ:新泽西州
NM:新墨西哥州 NY:纽约州 NC:北卡罗来纳州 ND:北达科他州 OH:俄亥俄州 OK:俄克拉何马州 OR:俄勒冈州 PA:宾夕法尼亚州 RI:罗得岛州 SC:南卡罗来纳州
SD:南达科他州 TN:田纳西州 TX:得克萨斯州 UT:犹他州 VT:佛蒙特州 VA:弗吉尼亚州 WA:华盛顿州 WV:西弗吉尼亚州 WI:威斯康星州 WY:怀俄明州 AK:阿拉斯加州 HI:夏威夷州""".split())
# 地图上先写哪些城市的名字，按城市本身大小分三档，和消费多少无关。第一档在世界地图上就写，不在表里的放大后有空位才写
SIZES = {c.strip(): i for i, line in enumerate("""New York NY, Los Angeles CA, Chicago IL, Houston TX, Dallas TX, Miami FL, Atlanta GA, Washington DC, San Francisco CA, Seattle WA, Denver CO, Honolulu HI, Beijing CN, Shanghai CN, Guangzhou CN, Shenzhen CN, Chengdu CN, Chongqing CN, Wuhan CN, Xi'an CN, Hong Kong HK, Taipei TW, Tokyo JP, Osaka JP, Seoul KR, Singapore SG, Bangkok TH, Kuala Lumpur MY, Hanoi VN, Jakarta ID, Manila PH, Delhi IN, Mumbai IN, Dubai AE, Istanbul TR, London GB, Paris FR, Berlin DE, Rome IT, Madrid ES, Moscow RU, Cairo EG, Johannesburg ZA, Nairobi KE, Sydney AU, Melbourne AU, Auckland NZ, Toronto CA, Vancouver CA, Mexico City MX, Sao Paulo BR, Buenos Aires AR, Santiago CL, Lima PE, Bogota CO
Philadelphia PA, Boston MA, Phoenix AZ, San Diego CA, San Antonio TX, Austin TX, San Jose CA, Detroit MI, Minneapolis MN, Tampa FL, Orlando FL, St. Louis MO, Baltimore MD, Charlotte NC, Portland OR, Las Vegas NV, Nashville TN, Kansas City MO, Columbus OH, Cleveland OH, Pittsburgh PA, New Orleans LA, Salt Lake City UT, Indianapolis IN, Cincinnati OH, Milwaukee WI, Memphis TN, Oklahoma City OK, Raleigh NC, Sacramento CA, Jacksonville FL, Fort Worth TX, El Paso TX, Albuquerque NM, Anchorage AK, Kunming CN, Hangzhou CN, Nanjing CN, Tianjin CN
Omaha NE, Wichita KS, Tulsa OK, Little Rock AR, Louisville KY, Richmond VA, Charleston SC, Columbia SC, Greensboro NC, Durham NC, Amarillo TX, Lubbock TX, Arlington TX, Brooklyn NY, Queens NY, Buffalo NY, Rochester NY, Albany NY, Hartford CT, Providence RI, Manchester NH, Newark NJ, Birmingham AL, Jackson MS, Knoxville TN, Chattanooga TN, Des Moines IA, Madison WI, Boise ID, Spokane WA, Fresno CA, Tucson AZ, Colorado Springs CO, Savannah GA, Norfolk VA, Burlington VT, Portland ME, Billings MT, Fargo ND, Sioux Falls SD, Cheyenne WY""".splitlines(), 1) for c in line.split(",")}
# 国家和地区：两位代码、三位代码、中文名、英文名
COUNTRIES = {p[0]: (p[1], p[2], p[3].replace("_", " ")) for p in (x.split(":") for x in """CN:CHN:中国:China HK:HKG:中国香港:Hong_Kong MO:MAC:中国澳门:Macau TW:TWN:中国台湾:Taiwan JP:JPN:日本:Japan KR:KOR:韩国:South_Korea SG:SGP:新加坡:Singapore
TH:THA:泰国:Thailand MY:MYS:马来西亚:Malaysia VN:VNM:越南:Vietnam ID:IDN:印度尼西亚:Indonesia PH:PHL:菲律宾:Philippines IN:IND:印度:India AE:ARE:阿联酋:United_Arab_Emirates
TR:TUR:土耳其:Turkey GB:GBR:英国:United_Kingdom FR:FRA:法国:France DE:DEU:德国:Germany IT:ITA:意大利:Italy ES:ESP:西班牙:Spain PT:PRT:葡萄牙:Portugal
NL:NLD:荷兰:Netherlands BE:BEL:比利时:Belgium CH:CHE:瑞士:Switzerland AT:AUT:奥地利:Austria CZ:CZE:捷克:Czechia HU:HUN:匈牙利:Hungary PL:POL:波兰:Poland
GR:GRC:希腊:Greece SE:SWE:瑞典:Sweden DK:DNK:丹麦:Denmark NO:NOR:挪威:Norway FI:FIN:芬兰:Finland IE:IRL:爱尔兰:Ireland RU:RUS:俄罗斯:Russia EG:EGY:埃及:Egypt
ZA:ZAF:南非:South_Africa KE:KEN:肯尼亚:Kenya MA:MAR:摩洛哥:Morocco AU:AUS:澳大利亚:Australia NZ:NZL:新西兰:New_Zealand CA:CAN:加拿大:Canada MX:MEX:墨西哥:Mexico
BR:BRA:巴西:Brazil AR:ARG:阿根廷:Argentina CL:CHL:智利:Chile PE:PER:秘鲁:Peru CO:COL:哥伦比亚:Colombia""".split())}
# 公司名里的城市是注册地，不代表去过
OFFICE = re.compile("科技|网络|信息技术|电子商务|航空|旗舰店")


def project(lon, lat):
    """自然地球投影，整个世界宽 960，和页面上地图的坐标一致。"""
    x, y = math.radians(lon), math.radians(lat)
    q = y * y
    across = x * (0.8707 + q * (-0.131979 + q * (-0.013791 + q ** 3 * (0.003971 - 0.001529 * q))))
    up = y * (1.007226 + q * (0.015085 + q * q * (-0.044475 + 0.028874 * q - 0.005916 * q * q)))
    return round(500 + 175.5 * across, 3), round(322 - 175.5 * up, 3)


# 陆地和国界的路径，由 Natural Earth 1:110m（公有领域）按上面的投影生成，第一行陆地，第二行国界
LAND, BORDERS = (HERE / "world_map.txt").read_text(encoding="utf-8").splitlines()
MAP = {"land": LAND, "borders": BORDERS}


class Places:
    """城市表的列是 name、state、lat、lon、match，美国以外的写 country 不写 state。match 可空，银行把城市名写短了，或要靠别的字样认出来时才填。"""

    def __init__(self, book):
        self.by_state, self.abroad = {}, []
        for path in (book / "cities.csv", HERE / "us_cities.csv", HERE / "world_cities.csv"):
            if not path.exists():
                continue
            with open(path, encoding="utf-8-sig", newline="") as f:
                for c in csv.DictReader(f):
                    x, y = project(float(c["lon"]), float(c["lat"]))
                    if land := c.get("country"):
                        if land not in COUNTRIES:
                            raise ValueError(L(f"{path.name} 里的国家代码 {land} 不认识", f"Unknown country {land} in {path.name}"))
                        city = {"n": c.get("zh") or c["name"], "e": c["name"], "s": COUNTRIES[land][1], "c": land, "x": x, "y": y, "m": SIZES.get(f"{c['name']} {land}", 3 if path.name == "world_cities.csv" else 4)}
                        ends = re.compile(rf"\b{re.escape(c['name'])},? ?({land}|{COUNTRIES[land][0]})$", re.I)
                        self.abroad.append((ends, c.get("match"), city))
                        continue
                    if c["state"] not in STATES:
                        raise ValueError(L(f"{path.name} 里的州 {c['state']} 不认识", f"Unknown state {c['state']} in {path.name}"))
                    p = re.compile(rf"{re.escape(c.get('match') or c['name'])},? ?{c['state']}$", re.I)
                    self.by_state.setdefault(c["state"], []).append((p, {"n": c["name"], "s": STATES[c["state"]], "c": "US", "x": x, "y": y, "m": SIZES.get(f"{c['name']} {c['state']}", 4)}))

    def find(self, desc):
        """看结尾的城市和州或国家，返回（城市，匹配结果），没有就都是空。"""
        d = desc.strip()
        for p, city in self.by_state.get(d[-2:].upper(), []):
            if m := p.search(d):
                return city, m
        return next(((city, m) for p, _, city in self.abroad if (m := p.search(d))), (None, None))

    def named(self, desc):
        """中文账单没有固定的城市位置，看描述里有没有出现。自己写了 match 的先看。"""
        for _, match, city in self.abroad:
            if match and re.search(match, desc):
                return city
        if OFFICE.search(desc):
            return None
        return next((city for _, _, city in self.abroad if not city["n"].isascii() and city["n"] in desc), None)
