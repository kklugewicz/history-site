"""The Holy Roman Empire as its member states, and the Habsburg lands as one country (scripts/build_hre.py).

historical-basemaps draws the Empire as one blob from 1000 to 1715. scripts/build_hre.py cuts that blob into the states
listed here, border file by border file, keeps the Empire itself as a "realm": a red dashed outline around all of its
land with its name, drawn by the page over the states (index.html, "the Holy Roman Empire's outline"). Each state inside
gets properties.realm = 'Holy Roman Empire'; states partly inside (the Austrian Empire with Hungary, Prussia with East
Prussia) get it too, and only their land inside is in the outline.

States are built from modern districts (Eurostat's NUTS-3 regions), so their borders are approximate: the Empire's
states were a patchwork of hundreds of pieces, and the map shows the big ones. A district goes to the first rule that
takes it. Rules:

  R(name, first year, last year, *tokens, sub=None, realm=True)
    the state for border files whose year falls in [first, last]
    tokens  'DE21'      every district whose NUTS id starts so (DE21: Upper Bavaria)
            '-DE215'    but not these
            'C:<name>'  a district that Cliopatria's polity of that name covers at least half of in that year (the
                        Habsburg lands, which no modern line follows); with
            '&AT'       only districts starting so (several '&' tokens: any of them)
    sub     the realm-wide group it belongs to on the simplified map ('Habsburg Empire', 'Sweden')
    realm   False for land the blob holds that was never the Empire's (Royal Hungary, the Papal States)

What no rule takes goes to its Imperial Circle (from 1492: the many small counties, abbeys, knights and free cities of
Swabia, Franconia and the rest, CIRCLES below) or, before the circles, to the neighbouring state it shares most border
with. Italy's leftovers are the Kingdom of Italy (to 1278) or Imperial Italy (from 1279).

HABSBURG lists, file by file, the states of the Habsburgs while they held Spain (1516 to 1700, and Portugal 1580 to
1640): on the map they are one country, the Habsburg Empire, in one colour, named once over Spain. TAG lists states the
blob leaves out that were in the Empire, file by file, and MASK the Empire's land for states partly inside it.
"""

REALM = 'Holy Roman Empire'
REALM_YEARS = (962, 1806)
HABSBURG_GROUP = 'Habsburg Empire'

RULES = []


def R(name, a, b, *tokens, sub=None, realm=True):
    RULES.append(dict(name=name, a=a, b=b, tokens=tokens, sub=sub, realm=realm))


# ---------- districts, by modern name ----------
WURTT = ['DE111', 'DE112', 'DE113', 'DE114', 'DE115', 'DE116', 'DE118', 'DE11C', 'DE12A', 'DE12B', 'DE12C', 'DE141', 'DE142']
BADEN = ['DE121', 'DE122', 'DE123', 'DE124', 'DE129', 'DE133', 'DE139']
PALAT = ['DE125', 'DE126', 'DE127', 'DE128', 'DEB31', 'DEB32', 'DEB33', 'DEB34', 'DEB36', 'DEB37', 'DEB3A', 'DEB3B', 'DEB3C',
         'DEB3D', 'DEB3E', 'DEB3F', 'DEB3G', 'DEB3H', 'DEB3I', 'DEB3K', 'DEB14']
MAINZ = ['DEB35', 'DEB3J', 'DE714', 'DE71D', 'DE261', 'DE264', 'DE269', 'DEG01', 'DEG06']
TRIER = ['DEB2', 'DEB11', 'DEB17', 'DEB1C', 'DEB1D', 'DEB1A', 'DEB1B', 'DEB15', 'DE723']
COLOGNE = ['DEA22', 'DEA23', 'DEA27', 'DEA2C', 'DEA28', 'DEB12', 'DEA57', 'DEA59', 'DEA5B', 'DEA36']
JULICH_BERG = ['DEA2D', 'DEA26', 'DEA29', 'DEA15', 'DEA1D', 'DEA11', 'DEA18', 'DEA19', 'DEA1A', 'DEA1C', 'DEA2A', 'DEA2B',
               'DEA24', 'DEA16', 'DEA17']
CLEVES_MARK = ['DEA1B', 'DEA1F', 'DEA12', 'DEA51', 'DEA52', 'DEA53', 'DEA54', 'DEA55', 'DEA56', 'DEA58', 'DEA5C']
RAVENSBERG = ['DEA41', 'DEA43', 'DEA46']   # with Minden, Brandenburg's from 1614 and 1648
MUNSTER = ['DEA33', 'DEA34', 'DEA35', 'DEA37', 'DEA38', 'DE948', 'DE949', 'DE94F']
OLDENBURG = ['DE943', 'DE946', 'DE94D', 'DE94A', 'DE94G', 'DE941', 'DE945']
EFRISIA = ['DE947', 'DE942', 'DE94C', 'DE94H']
BREMEN = ['DE932', 'DE939', 'DE937', 'DE936', 'DE93B', 'DE502']
LUNEBURG = ['DE931', 'DE933', 'DE934', 'DE935', 'DE938', 'DE93A', 'DE929', 'DE922', 'DE923', 'DE927', 'DE928', 'DE91C', 'DE918']
BRUNSWICK = ['DE911', 'DE912', 'DE913', 'DE914', 'DE91B', 'DE917', 'DE916', 'DE926']
WELF = LUNEBURG + BRUNSWICK
MECKLENBURG = ['DE803', 'DE804', 'DE80J', 'DE80K', 'DE80M', 'DE80O']
POMERANIA = ['DE80L', 'DE80N', 'PL42']
SWEDISH_POM = ['DE80L', 'DE80N', 'PL424', 'PL428']
HOLSTEIN = ['DEF02', 'DEF04', 'DEF05', 'DEF08', 'DEF09', 'DEF0A', 'DEF0D', 'DEF0E', 'DEF0F']
SCHLESWIG = ['DEF01', 'DEF07', 'DEF0B', 'DEF0C']
SAXONY = ['DED', 'DEE0E', 'DEE08', 'DEE0B', 'DE407', '-DED2C', '-DED2D']
THURINGIA = ['DEG', '-DEG01', '-DEG06', '-DEG07']
ANHALT = ['DEE01', 'DEE05']
MAGDEBURG = ['DEE03', 'DEE07', 'DEE0C', 'DEE06', 'DEE02']
UPPER_LUSATIA = ['DED2C', 'DED2D']
LOWER_LUSATIA = ['DE402', 'DE40G', 'DE40B', 'DE406']
SILESIA = ['PL51', 'PL52', 'PL225', 'PL227', 'PL228', 'PL229', 'PL22A', 'PL22C', 'PL432']
BRANDENBURG = ['DE40', 'DE30', 'DEE04', 'DEE0D', 'PL431']
HESSE = ['DE731', 'DE733', 'DE734', 'DE735', 'DE737', 'DE721', 'DE724', 'DE725', 'DE711', 'DE716', 'DE717', 'DE71B']
WURZBURG = ['DE262', 'DE263', 'DE265', 'DE266', 'DE267', 'DE268', 'DE26A', 'DE26B', 'DE26C']
BAMBERG = ['DE241', 'DE245', 'DE248', 'DE24A', 'DE24C']
BAYREUTH = ['DE242', 'DE246', 'DE244', 'DE249', 'DE24B', 'DE24D']
ANSBACH = ['DE251', 'DE256', 'DE25A', 'DE25C', 'DE25B']
SALZBURG = ['AT32', 'DE215']
BAVARIA = ['DE21', 'DE22', '-DE215']
TYROL = ['AT33', 'ITH1', 'ITH2']
AUSTRIA = ['AT12', 'AT13', 'AT31', 'AT22']
CARINTHIA = ['AT21', 'SI']
LORRAINE = ['FRF3']
LUXEMBOURG = ['LU', 'BE34']
BRABANT = ['BE10', 'BE21', 'BE24', 'BE31', 'NL41']
HOLLAND = ['NL32', 'NL33', 'NL34']
FLANDERS = ['BE23', 'BE25']
HAINAUT = ['BE32']
LIEGE = ['BE33', 'BE22', 'BE35', 'NL42']
UTRECHT = ['NL31', 'NL21', 'NL23']
GUELDERS = ['NL22', 'DEA1E']
SWISS = ['CH', 'LI']
ITALY_N = ['ITC', 'ITH3', 'ITH4', 'ITH5', 'ITI1', 'ITI2', 'ITI3', 'ITI4']
MILAN = ['ITC41', 'ITC42', 'ITC43', 'ITC46', 'ITC48', 'ITC49', 'ITC4A', 'ITC4C', 'ITC4D', 'ITC15', 'ITC12', 'ITC44']
SAVOY = ['FRK27', 'FRK28', 'FRL03', 'ITC11', 'ITC2', 'ITC13', 'ITC16', 'ITC17']
HUNGARY = ['HU', 'SK', 'HR', 'AT11', 'RO', 'RS']
# where Cliopatria's Habsburg lands are the Empire's (Austria, the Slovene lands, Tyrol, Further Austria, Sundgau)
HABSBURG_HOME = ['&AT', '&SI', '&ITH', '&DE1', '&DE27', '&FRF1', '&CH']

# land the blob holds that was Hungary's (the Burgenland, the Slovak and Croatian borders): the Hungary of each file
R('Magyars', 962, 1099, *HUNGARY, realm=False)
R('Hungary', 1100, 1399, *HUNGARY, realm=False)
R('Kingdom of Hungary', 1400, 1491, *HUNGARY, realm=False)
R('Imperial Hungary', 1492, 1525, *HUNGARY, realm=False)

# ---------- the Ottonian and Salian Empire: the stem duchies (border files 1000 and 1100) ----------
R('Bohemia', 962, 1197, 'CZ', 'C:Duchy of Bohemia')
R('Papal States', 962, 1500, 'C:Papal States', realm=False)
R('Duchy of Bavaria', 962, 1155, 'DE21', 'DE22', 'DE23', 'AT31', 'AT12', 'AT13', 'AT32', 'AT33', 'ITH1')
R('Duchy of Carinthia', 976, 1199, 'AT21', 'AT22', 'SI', 'ITH2', 'ITH3', 'ITH4')
R('Duchy of Swabia', 962, 1268, 'DE1', 'DE27', 'FRF1', 'CH', 'LI', 'AT34', '-DE125', '-DE126', '-DE127', '-DE128', '-DE11B')
R('Duchy of Franconia', 962, 1199, 'DE24', 'DE25', 'DE26', 'DE7', 'DEB3', 'DE125', 'DE126', 'DE127', 'DE128', 'DE11B')
R('Lotharingia', 962, 1199, 'FRF3', 'LU', 'BE', 'NL', 'DEA1', 'DEA2', 'DEB1', 'DEB2', 'DEC')
R('Duchy of Saxony', 962, 1199, 'DE9', 'DE5', 'DE6', 'DEA3', 'DEA4', 'DEA5', 'DEE', 'DEG', 'DED', 'DE4', 'DE3', 'DE8',
  *HOLSTEIN, 'DEF06', 'DEF03')
R('Kingdom of Italy', 962, 1278, *ITALY_N)

# ---------- the Hohenstaufen Empire after the fall of Henry the Lion (border file 1200) ----------
R('Bohemia', 1198, 1278, 'CZ')
R('Austria', 1156, 1278, *AUSTRIA)
R('Carinthia', 1200, 1278, *CARINTHIA)
R('Salzburg', 1200, 1802, *SALZBURG)
R('Bavaria', 1156, 1278, 'DE21', 'DE22', 'DE23', *TYROL, '-DE215')
R('Franconia', 1200, 1278, 'DE24', 'DE25', 'DE26', 'DE11B')
R('Thuringia', 1200, 1263, 'DEG', 'DE73', 'DE72')
R('Palatinate', 1200, 1278, *PALAT)
R('Mainz', 1200, 1278, *MAINZ, 'DE71')
R('Trier', 1200, 1278, *TRIER)
R('Cologne', 1200, 1278, *COLOGNE, 'DEA5', 'DEA2')
R('Lorraine', 1200, 1278, *LORRAINE, 'DEC')
R('Brabant', 1200, 1278, *BRABANT)
R('Holland', 1200, 1278, *HOLLAND)
R('Flanders', 1200, 1278, *FLANDERS, *HAINAUT)
R('Liège', 1200, 1278, *LIEGE)
R('Luxembourg', 1200, 1278, *LUXEMBOURG)
R('Utrecht', 1200, 1278, *UTRECHT, *GUELDERS)
R('Brunswick', 1200, 1278, *WELF)
R('Saxony', 1200, 1278, 'DEE0E', 'DEF06', *ANHALT)
R('Brandenburg', 1200, 1278, *BRANDENBURG)
R('Meissen', 1200, 1278, 'DED')
R('Magdeburg', 1200, 1278, *MAGDEBURG, 'DEE0A', 'DEE08', 'DEE0B')
R('Bremen', 1200, 1278, *BREMEN, 'DE501')
R('Holstein', 1200, 1278, *HOLSTEIN)
R('Mecklenburg', 1200, 1278, *MECKLENBURG)
R('Pomerania', 1200, 1278, *POMERANIA)
R('Münster', 1200, 1278, *MUNSTER, 'DEA4', 'DE944', 'DE94E')

# ---------- the late Middle Ages (border files 1279, 1300, 1400) ----------
R('Swiss Confederation', 1291, 1491, 'C:Swiss Confederation', '&CH')
R('Bohemia', 1279, 1299, 'CZ')
R('Bohemia', 1300, 1491, 'CZ', *SILESIA, *UPPER_LUSATIA)
R('Salzburg', 1279, 1802, *SALZBURG)
R('Carinthia', 1279, 1299, *CARINTHIA, 'AT33', 'ITH1')
R('Austria', 1279, 1299, *AUSTRIA)
R('Austria', 1300, 1515, 'C:House of Habsburg', 'C:Habsburg Monarchy', *HABSBURG_HOME)
R('Austria', 1300, 1515, *AUSTRIA, *CARINTHIA, *TYROL)
R('Palatinate', 1279, 1299, *PALAT)
R('Palatinate', 1300, 1621, *PALAT, 'DE23')
R('Bavaria', 1279, 1621, *BAVARIA, 'DE23')
R('Württemberg', 1279, 1806, *WURTT)
R('Baden', 1279, 1806, *BADEN)
R('Mainz', 1279, 1802, *MAINZ)
R('Trier', 1279, 1802, *TRIER)
R('Cologne', 1279, 1802, *COLOGNE)
R('Lorraine', 1279, 1766, *LORRAINE)
R('Luxembourg', 1279, 1491, *LUXEMBOURG)
R('Brabant', 1279, 1491, *BRABANT)
R('Holland', 1279, 1491, *HOLLAND, *HAINAUT)
R('Flanders', 1279, 1491, *FLANDERS)
R('Liège', 1279, 1794, *LIEGE)
R('Utrecht', 1279, 1491, *UTRECHT)
R('Guelders', 1279, 1491, *GUELDERS)
R('Franche-Comté', 1279, 1491, 'FRC2')
R('Hesse', 1279, 1806, *HESSE)
R('Meissen', 1279, 1399, 'DED', 'DEG', '-DEG01', '-DEG06', '-DEG07')
R('Saxony', 1279, 1399, 'DEE0E', 'DE407')
R('Saxony', 1400, 1515, *SAXONY, *THURINGIA)
R('Anhalt', 1279, 1806, *ANHALT)
R('Magdeburg', 1279, 1679, *MAGDEBURG)
R('Brandenburg', 1279, 1613, *BRANDENBURG, '-DE402', '-DE40G', '-DE40B', '-DE406', '-DE407')
R('Brunswick', 1279, 1499, *WELF)
R('Bremen', 1279, 1647, *BREMEN)
R('Holstein', 1279, 1806, *HOLSTEIN)
R('Mecklenburg', 1279, 1806, *MECKLENBURG)
R('Pomerania', 1279, 1647, *POMERANIA)
R('Münster', 1279, 1802, *MUNSTER)
R('Oldenburg', 1279, 1806, *OLDENBURG)
R('Würzburg', 1279, 1802, *WURZBURG)
R('Bamberg', 1279, 1802, *BAMBERG)
R('Jülich-Berg', 1279, 1520, *JULICH_BERG)
R('Cleves-Mark', 1279, 1520, *CLEVES_MARK)
R('Savoy', 1279, 1797, 'C:County of Savoy', 'C:Duchy of Savoy', 'FRK27', 'FRK28', '&FR', '&IT', '&CH')
R('Milan', 1279, 1796, *MILAN)
R('Florence', 1279, 1569, 'C:Republic of Florence', '&ITI1')
R('Aquileia', 1279, 1419, 'C:Patriarchate of Aquileia', '&ITH4')
R('Genoa', 1279, 1797, 'FRM', 'ITC3', realm=False)   # the basemap puts Genoa's Corsica in the Empire
R('Provence', 1279, 1481, 'FRL0', '-FRL03')
R('Dauphiné', 1279, 1348, 'FRK24', 'FRK23', 'FRL02')

# ---------- the early modern Empire (border files 1492 to 1715) ----------
R('Swiss Confederation', 1492, 1648, *SWISS)
R('Habsburg Netherlands', 1492, 1515, 'BE', 'NL', 'LU', '-BE33', '-BE22', '-BE35', '-NL42')
R('Habsburg Netherlands', 1516, 1699, 'BE', 'NL', 'LU', '-BE33', '-BE22', '-BE35', '-NL42', sub=HABSBURG_GROUP)
R('Habsburg Netherlands', 1700, 1714, 'BE', 'NL', 'LU', '-BE33', '-BE22', '-BE35', '-NL42', sub='Spain')   # the Spanish Netherlands, Austrian from 1714
R('Franche-Comté', 1492, 1678, 'FRC2', sub=HABSBURG_GROUP)
R('Royal Hungary', 1526, 1699, *HUNGARY, sub=HABSBURG_GROUP, realm=False)
R('Bohemia', 1492, 1525, 'CZ', *SILESIA, *UPPER_LUSATIA, *LOWER_LUSATIA)
R('Bohemia', 1526, 1634, 'CZ', *SILESIA, *UPPER_LUSATIA, *LOWER_LUSATIA, sub=HABSBURG_GROUP)
R('Bohemia', 1635, 1699, 'CZ', *SILESIA, sub=HABSBURG_GROUP)
R('Bohemia', 1700, 1741, 'CZ', *SILESIA, sub='Austrian Empire')
R('Austria', 1492, 1515, *AUSTRIA, *CARINTHIA, *TYROL, 'C:House of Habsburg', 'C:Habsburg Monarchy', *HABSBURG_HOME,
  sub=HABSBURG_GROUP)
R('Austria', 1516, 1649, *AUSTRIA, *CARINTHIA, *TYROL, 'C:Habsburg Monarchy', 'C:Kingdom of Spain', *HABSBURG_HOME,
  sub=HABSBURG_GROUP)
R('Austrian Empire', 1650, 1699, *AUSTRIA, *CARINTHIA, *TYROL, 'C:Habsburg Monarchy', *HABSBURG_HOME, sub=HABSBURG_GROUP)
R('Austrian Empire', 1700, 1806, *AUSTRIA, *CARINTHIA, *TYROL, 'C:Habsburg Monarchy', *HABSBURG_HOME)
R('Palatinate', 1622, 1806, *PALAT)
R('Bavaria', 1622, 1806, *BAVARIA, 'DE23')
R('Saxony', 1516, 1634, *SAXONY)
R('Saxony', 1635, 1806, *SAXONY, *UPPER_LUSATIA, *LOWER_LUSATIA)
R('Thuringia', 1516, 1806, *THURINGIA)
R('Brandenburg', 1614, 1647, *BRANDENBURG, *CLEVES_MARK, 'DEA41', 'DEA43', '-DE402', '-DE40G', '-DE40B', '-DE406', '-DE407')
R('Brandenburg', 1648, 1679, *BRANDENBURG, *CLEVES_MARK, *RAVENSBERG, 'DEE09', 'PL426', 'PL427', '-DE402', '-DE40G',
  '-DE40B', '-DE406', '-DE407')
R('Brandenburg', 1680, 1806, *BRANDENBURG, *CLEVES_MARK, *RAVENSBERG, *MAGDEBURG, 'PL426', 'PL427', '-DE402', '-DE40G',
  '-DE40B', '-DE406', '-DE407')
R('Swedish Pomerania', 1648, 1806, *SWEDISH_POM, sub='Sweden')
R('Bremen-Verden', 1648, 1714, *BREMEN, sub='Sweden')
R('Jülich-Cleves-Berg', 1521, 1613, *JULICH_BERG, *CLEVES_MARK)
R('Jülich-Berg', 1614, 1806, *JULICH_BERG)
R('Brunswick-Lüneburg', 1500, 1691, *LUNEBURG)
R('Hanover', 1692, 1806, *LUNEBURG)
R('Brunswick', 1500, 1806, *BRUNSWICK)
R('East Frisia', 1492, 1806, *EFRISIA)
R('Ansbach', 1492, 1791, *ANSBACH)
R('Bayreuth', 1492, 1791, *BAYREUTH)

# ---------- what the rules leave ----------
# the Imperial Circles (1500 to 1806), by NUTS-2 region: the small states they grouped
CIRCLES = {
    'Swabian Circle': ['DE1', 'DE27', 'FRF1', 'CH', 'LI', 'AT34'],
    'Franconian Circle': ['DE24', 'DE25', 'DE26'],
    'Bavarian Circle': ['DE21', 'DE22', 'DE23', 'AT'],
    'Upper Rhenish Circle': ['DE7', 'DEB3', 'DEC', 'FRF3', 'DEB15', 'DEB14'],
    'Electoral Rhenish Circle': ['DEB1', 'DEB2', 'DEA2'],
    'Westphalian Circle': ['DEA', 'DE94', 'NL', 'BE'],
    'Lower Saxon Circle': ['DE9', 'DE5', 'DE6', 'DEF', 'DE8', 'DEE'],
    'Upper Saxon Circle': ['DED', 'DEG', 'DE4', 'DE3', 'PL'],
    'Austrian Circle': ['SI', 'ITH1', 'ITH2', 'ITH4'],
    'Burgundian Circle': ['FRC2', 'LU'],
}
CIRCLES_FROM = 1492
ITALY_LEFTOVER = [(962, 1278, 'Kingdom of Italy'), (1279, 1806, 'Imperial Italy')]
ITALY_PREFIX = ['IT', 'FRL', 'FRK2', 'CH07', 'SI04']

# ---------- states the blob leaves out that were in the Empire, file by file ----------
TAG = {
    '1100': ['Burgandy'], '1200': ['Burgandy'],
    '1492': ['Swiss Confederation'], '1500': ['Swiss Confederation'], '1516': ['Swiss Confederation'],
    '1530': ['Habsburg Netherlands', 'Savoy', 'Swiss Confederation', 'Republic of the Seven Zenden'],
    '1580': ['Habsburg Netherlands', 'Savoy', 'Swiss Confederation', 'Republic of the Seven Zenden'],
    '1600': ['Habsburg Netherlands', 'Savoy', 'Swiss Confederation', 'Republic of the Seven Zenden', 'Dutch Republic'],
    '1640': ['Habsburg Netherlands', 'Savoy', 'Swiss Confederation', 'Republic of the Seven Zenden', 'Dutch Republic'],
    '1650': ['Luxembourg', 'Franche-Comté'],
    '1700': ['Luxembourg'],
}
# files that have no blob left: every state over the Empire's land (MASK) is tagged, those partly inside (Austria with
# Hungary, Prussia with East Prussia) for their land inside
MASK_FILES = ['1715', '1783', '1800']
MASK = [  # (NUTS prefixes, last year)
    (['DE', 'AT', 'CZ', 'SI', 'LU', 'ITH1', 'ITH2', 'ITH43', 'ITH44', 'PL51', 'PL52', 'PL42', 'PL43',
      'PL225', 'PL227', 'PL228', 'PL229', 'PL22A', 'PL22C', '-AT11', '-DEF01', '-DEF07', '-DEF0B', '-DEF0C'], 1806),
    (['BE'], 1794), (['NL', 'CH', 'LI', 'FRF1'], 1648), (['FRF3'], 1766), (['FRC2'], 1678), (['FRK27', 'FRK28', 'FRL03'], 1796)]
MASK_SKIP = {'France', 'Poland', 'Polish–Lithuanian Commonwealth', 'Batavian Republic', 'Helvetic Republic', 'Netherlands',
             'Dutch Republic', 'Swiss Confederation', 'Kingdom of Sardinia', 'Sardinia-Piedmont', 'Venice', 'Venetia',
             'Republic of the Seven Zenden', 'Russian Empire', 'Lombardy'}

# ---------- the Habsburgs' lands while they held Spain ----------
# per file: names in the file that join the Habsburg Empire (besides rules with sub=HABSBURG_GROUP)
SPAIN = ['Spain', 'Sardinia', 'Naples', 'Sicily', 'Milan', 'Cuba (Spain)', 'Hispaniola (Spain)', 'Viceroyalty of New Spain',
         'Viceroyalty of Peru', 'Florida', 'Philippines', 'Luxembourg', 'Franche-Comté', 'Habsburg Netherlands']
PORTUGAL = ['Portugal', 'Malacca']
HABSBURG = {
    '1492': [], '1500': [],
    '1516': SPAIN, '1530': SPAIN, '1580': SPAIN + PORTUGAL, '1600': SPAIN + PORTUGAL, '1640': SPAIN, '1650': SPAIN,
}
# the new border years the Habsburgs need (from the file before): Spain's crowns to Charles in 1516, Portugal to Philip II
# in 1580 and free again in 1640
NEW_FILES = {'1516': '1500', '1580': '1530', '1640': '1600'}
