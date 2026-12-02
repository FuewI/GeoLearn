"""Small, accurate demonstration dataset for GeoLearn."""

LANGUAGES = [
    ('Aymara', 'ay'),
    ('Bulgarian', 'bg'),
    ('Chinese', 'zh'),
    ('Danish', 'da'),
    ('Dutch', 'nl'),
    ('English', 'en'),
    ('Finnish', 'fi'),
    ('French', 'fr'),
    ('German', 'de'),
    ('Icelandic', 'is'),
    ('Japanese', 'ja'),
    ('Korean', 'ko'),
    ('Norwegian', 'no'),
    ('Quechua', 'qu'),
    ('Spanish', 'es'),
    ('Swedish', 'sv'),
    ('Thai', 'th'),
]

CATEGORY_DESCRIPTIONS = {
    'flags': 'Colours, symbols and layouts that make national flags easy to tell apart.',
    'architecture': 'Building styles, roofs, materials and city layouts that reveal a region.',
    'languages': 'Scripts, alphabets and spelling patterns you can spot on signs.',
    'countries-and-capitals': 'Countries, their capitals and how they fit on the map.',
    'infrastructure': 'Roads, road markings, signs, bollards and utility poles.',
    'nature-and-landscapes': 'Vegetation, terrain, soil and climate clues.',
    'culture': 'Everyday customs, religion and traditions visible in public spaces.',
    'landmarks': 'Famous buildings and natural sites recognised around the world.',
}

# (name, slug, ISO2, ISO3, continent code, languages, description)
COUNTRIES = [
    ('Bulgaria', 'bulgaria', 'BG', 'BGR', 'EU', ['bg'],
     'A Balkan country on the Black Sea coast. Bulgarian is written in the Cyrillic alphabet, '
     'which was developed in the First Bulgarian Empire in the 9th–10th centuries.'),
    ('China', 'china', 'CN', 'CHN', 'AS', ['zh'],
     'The most populous country in East Asia. Mainland China writes Chinese with simplified characters.'),
    ('Denmark', 'denmark', 'DK', 'DNK', 'EU', ['da'],
     'A Nordic country made up of the Jutland peninsula and hundreds of islands. Its red-and-white '
     'flag, the Dannebrog, is the model for the other Nordic cross flags.'),
    ('Finland', 'finland', 'FI', 'FIN', 'EU', ['fi', 'sv'],
     'A Nordic country of forests and tens of thousands of lakes. Finnish and Swedish are both '
     'official languages, so many signs are bilingual.'),
    ('France', 'france', 'FR', 'FRA', 'EU', ['fr'],
     'A large Western European country stretching from the English Channel to the Mediterranean '
     'and the Alps.'),
    ('Germany', 'germany', 'DE', 'DEU', 'EU', ['de'],
     'A federal republic in Central Europe made up of 16 states.'),
    ('Iceland', 'iceland', 'IS', 'ISL', 'EU', ['is'],
     'A volcanic island in the North Atlantic, known for glaciers, geysers and lava fields.'),
    ('Japan', 'japan', 'JP', 'JPN', 'AS', ['ja'],
     'An island country in East Asia. Japanese is written with a mix of kanji, hiragana and katakana.'),
    ('Netherlands', 'netherlands', 'NL', 'NLD', 'EU', ['nl'],
     'A low-lying country in north-western Europe, much of it at or below sea level. Amsterdam is the '
     'capital, while the government sits in The Hague.'),
    ('Nigeria', 'nigeria', 'NG', 'NGA', 'AF', ['en'],
     'The most populous country in Africa. English is the official language, alongside hundreds of '
     'local languages such as Hausa, Yoruba and Igbo.'),
    ('Norway', 'norway', 'NO', 'NOR', 'EU', ['no'],
     'A Nordic country on the western side of the Scandinavian Peninsula, famous for its fjords.'),
    ('Peru', 'peru', 'PE', 'PER', 'SA', ['es', 'qu', 'ay'],
     'A South American country spanning the Pacific coast, the Andes and the Amazon rainforest. '
     'Spanish, Quechua and Aymara are official languages.'),
    ('South Korea', 'south-korea', 'KR', 'KOR', 'AS', ['ko'],
     'A country on the southern half of the Korean Peninsula. Korean is written in Hangul.'),
    ('Sweden', 'sweden', 'SE', 'SWE', 'EU', ['sv'],
     'The largest Nordic country by population, on the eastern side of the Scandinavian Peninsula.'),
    ('Thailand', 'thailand', 'TH', 'THA', 'AS', ['th'],
     'A country in mainland Southeast Asia. Thai is written in its own script without spaces between words.'),
]

# (ISO2, name, slug, is_capital, latitude, longitude, description)
CITIES = [
    ('BG', 'Sofia', 'sofia', True, '42.697700', '23.321900',
     'Bulgaria\'s capital, at the foot of Vitosha mountain.'),
    ('BG', 'Plovdiv', 'plovdiv', False, '42.135400', '24.745300',
     'One of Europe\'s oldest continuously inhabited cities, with a Roman theatre in its old town.'),
    ('CN', 'Beijing', 'beijing', True, '39.904200', '116.407400',
     'China\'s capital, home to the Forbidden City.'),
    ('DK', 'Copenhagen', 'copenhagen', True, '55.676100', '12.568300',
     'Denmark\'s capital, on the islands of Zealand and Amager.'),
    ('FI', 'Helsinki', 'helsinki', True, '60.169900', '24.938400',
     'Finland\'s capital on the Gulf of Finland. Street signs are in Finnish and Swedish.'),
    ('FR', 'Paris', 'paris', True, '48.856600', '2.352200',
     'France\'s capital on the Seine.'),
    ('FR', 'Lyon', 'lyon', False, '45.764000', '4.835700',
     'A major city at the confluence of the Rhône and Saône rivers.'),
    ('DE', 'Berlin', 'berlin', True, '52.520000', '13.405000',
     'Germany\'s capital and largest city.'),
    ('DE', 'Munich', 'munich', False, '48.135100', '11.582000',
     'The capital of Bavaria, close to the Alps.'),
    ('IS', 'Reykjavík', 'reykjavik', True, '64.146600', '-21.942600',
     'Iceland\'s capital and the northernmost capital of a sovereign state.'),
    ('JP', 'Tokyo', 'tokyo', True, '35.676200', '139.650300',
     'Japan\'s capital and one of the largest metropolitan areas in the world.'),
    ('JP', 'Kyoto', 'kyoto', False, '35.011600', '135.768100',
     'Japan\'s imperial capital for over a thousand years, famous for its temples and shrines.'),
    ('JP', 'Osaka', 'osaka', False, '34.693700', '135.502300',
     'A major port and commercial city in the Kansai region.'),
    ('NL', 'Amsterdam', 'amsterdam', True, '52.367600', '4.904100',
     'The Dutch capital, known for its 17th-century canal ring of narrow gabled houses.'),
    ('NL', 'Rotterdam', 'rotterdam', False, '51.924400', '4.477700',
     'A port city largely rebuilt after 1940, now known for bold modern architecture.'),
    ('NL', 'The Hague', 'the-hague', False, '52.070500', '4.300700',
     'Seat of the Dutch government and parliament, and home to the International Court of Justice.'),
    ('NG', 'Abuja', 'abuja', True, '9.076500', '7.398600',
     'A planned city that replaced Lagos as Nigeria\'s capital in 1991.'),
    ('NG', 'Lagos', 'lagos', False, '6.524400', '3.379200',
     'Nigeria\'s largest city and main commercial centre, on the Atlantic coast.'),
    ('NO', 'Oslo', 'oslo', True, '59.913900', '10.752200',
     'Norway\'s capital, at the head of the Oslofjord.'),
    ('PE', 'Lima', 'lima', True, '-12.046400', '-77.042800',
     'Peru\'s capital on the Pacific coast, founded by the Spanish in 1535.'),
    ('PE', 'Cusco', 'cusco', False, '-13.532000', '-71.967500',
     'The historic capital of the Inca Empire, high in the Andes.'),
    ('KR', 'Seoul', 'seoul', True, '37.566500', '126.978000',
     'South Korea\'s capital on the Han River.'),
    ('SE', 'Stockholm', 'stockholm', True, '59.329300', '18.068600',
     'Sweden\'s capital, built across fourteen islands.'),
    ('TH', 'Bangkok', 'bangkok', True, '13.756300', '100.501800',
     'Thailand\'s capital on the Chao Phraya River. Its full ceremonial name is one of the longest place names in the world.'),
    ('TH', 'Chiang Mai', 'chiang-mai', False, '18.788300', '98.985300',
     'The largest city in northern Thailand, surrounded by mountains.'),
]

NORDIC = ['DK', 'NO', 'SE', 'FI', 'IS']
FLAG_IMAGE_CREDIT = 'National flag; illustration drawn for GeoLearn.'

# Each guide: metadata plus ordered sections (title, body, flag image ISO code or None).
GUIDES = [
    {
        'slug': 'recognising-dutch-architecture',
        'title': 'Recognising Dutch Architecture',
        'summary': 'Narrow canal houses, decorated gables, endless brick and bold modern Rotterdam: '
                   'learn the clues that say "Netherlands".',
        'difficulty': 'beginner',
        'status': 'published',
        'categories': ['architecture'],
        'countries': ['NL'],
        'sections': [
            ('Narrow canal houses',
             'Amsterdam\'s historic canal ring is lined with tall, narrow houses built mainly in the 17th '
             'and 18th centuries. Building plots along the canals were narrow, so merchants built upwards '
             'and backwards instead of sideways.\n\n'
             'Look for three to five storeys, very tall windows and houses pressed tightly together in a '
             'continuous row.'),
            ('Gables and hoisting beams',
             'The top of the façade, the gable, is the easiest way to recognise a Dutch canal house. Common '
             'shapes include step gables, neck gables, bell gables and simple spout gables.\n\n'
             'Many houses have a beam with a hook sticking out at the top. Staircases inside are steep and '
             'narrow, so furniture and goods were hoisted up the outside and taken in through the windows. '
             'Some façades lean forward slightly so that loads do not hit the wall.'),
            ('Brick everywhere',
             'Red and brown brick is the dominant building material across the Netherlands, from historic '
             'centres to post-war terraced housing. Rows of identical brick houses with large windows and '
             'small front gardens are a strong hint for the Netherlands.'),
            ('Modern Rotterdam',
             'Rotterdam\'s city centre was largely destroyed by bombing in May 1940. Instead of rebuilding '
             'the old town, the city became a showcase for modern architecture.\n\n'
             'Famous examples include the Cube Houses by Piet Blom, the Erasmus Bridge and the Markthal, '
             'a market hall with apartments arching over it.'),
            ('Quick checklist',
             'Brick terraced houses, decorated gables and large windows. Flat land with canals and ditches. '
             'Dedicated cycle paths, often surfaced with red asphalt. If you see all of these together, '
             'you are very likely in the Netherlands.'),
        ],
    },
    {
        'slug': 'identifying-asian-writing-systems',
        'title': 'Identifying Asian Writing Systems',
        'summary': 'Tell Chinese, Japanese, Korean and Thai apart in seconds by looking for a few '
                   'characteristic shapes.',
        'difficulty': 'beginner',
        'status': 'published',
        'categories': ['languages'],
        'countries': ['CN', 'JP', 'KR', 'TH'],
        'sections': [
            ('Chinese characters',
             'Chinese is written with characters (hanzi), most of which represent a syllable with a meaning. '
             'Characters are dense, square and often made of many strokes.\n\n'
             'Mainland China uses simplified characters, while Taiwan, Hong Kong and Macau use traditional '
             'characters with more strokes. A sign made only of complex square characters, with no rounded '
             'or circular shapes, is most likely Chinese.'),
            ('Japanese: three scripts at once',
             'Japanese mixes kanji (characters borrowed from Chinese) with two syllabic scripts: curvy '
             'hiragana and angular katakana.\n\n'
             'The quickest tell is hiragana. Simple, rounded symbols such as の, は and す scattered between '
             'complex characters mean you are looking at Japanese, not Chinese. The character の on its own '
             'is one of the most useful clues.'),
            ('Korean Hangul',
             'Hangul was created in the 15th century under King Sejong the Great. It is an alphabet: letters '
             'are grouped into square syllable blocks.\n\n'
             'Look for circles (ㅇ) and simple straight lines combined into blocks. Plenty of small circles '
             'and very few complex strokes means Korean.'),
            ('Thai script',
             'Thai is an abugida descended from the Khmer script. Most letters have a small loop at the start '
             'of the stroke, and vowels and tone marks can appear above, below or beside the consonants.\n\n'
             'Words are written without spaces between them; spaces usually mark the end of a phrase or '
             'sentence. Loopy letters that hang together in long unbroken strings mean Thai.'),
            ('Quick checklist',
             'Only dense square characters: Chinese. Square characters mixed with simple curvy symbols like '
             'の: Japanese. Square blocks with many circles: Korean. Loopy letters with marks above and below '
             'and few spaces: Thai.'),
        ],
    },
    {
        'slug': 'understanding-nordic-flags',
        'title': 'Understanding Nordic Flags',
        'summary': 'Denmark, Norway, Sweden, Finland and Iceland all use the Nordic cross. Learn the '
                   'colours and details that tell them apart.',
        'difficulty': 'beginner',
        'status': 'published',
        'categories': ['flags'],
        'countries': NORDIC,
        'cover_flags': NORDIC,
        'sections': [
            ('The Nordic cross',
             'All five Nordic countries use a cross whose vertical bar is shifted towards the flagpole side. '
             'This off-centre cross is called the Nordic or Scandinavian cross.\n\n'
             'Once you recognise the shape, you only need the colours to tell the flags apart.',
             None),
            ('Denmark',
             'A white cross on a red field. According to legend the Danish flag, the Dannebrog, fell from the '
             'sky in 1219, and it is often described as the oldest continuously used national flag. The other '
             'Nordic flags follow its design.',
             'DK'),
            ('Norway',
             'A red field with a blue cross bordered in white. Norway\'s flag combines red, white and blue, '
             'so it can be confused with Iceland\'s flag, which uses the same three colours the other way round.',
             'NO'),
            ('Sweden',
             'A yellow (gold) cross on a blue field. It is the only Nordic flag that uses yellow.',
             'SE'),
            ('Finland',
             'A blue cross on a white field, adopted in 1918. White and blue are said to represent '
             'snow and Finland\'s many lakes.',
             'FI'),
            ('Iceland',
             'A blue field with a red cross bordered in white. Compare it with Norway: Norway has a red field '
             'and a blue cross, while Iceland has a blue field and a red cross.',
             'IS'),
            ('Memory trick',
             'Red field: Denmark (plain white cross) or Norway (blue cross inside). Blue field: Sweden (yellow '
             'cross) or Iceland (red cross inside). White field: Finland.',
             None),
        ],
    },
    {
        'slug': 'introduction-to-japanese-architecture',
        'title': 'Introduction to Japanese Architecture',
        'summary': 'From timber houses with sliding doors to temples, shrines and dense modern streets: '
                   'the essentials of recognising Japan.',
        'difficulty': 'intermediate',
        'status': 'pending',
        'categories': ['architecture', 'culture'],
        'countries': ['JP'],
        'sections': [
            ('Traditional wooden houses',
             'Traditional Japanese houses are built around a timber frame with a raised floor. Rooms are '
             'divided by sliding doors: opaque fusuma and translucent shoji made of paper on a wooden lattice. '
             'Floors are covered with tatami mats made of woven rush.'),
            ('Roofs and tiles',
             'Many traditional buildings have heavy roofs covered with grey or dark clay tiles (kawara), often '
             'with gently curved eaves. The hip-and-gable irimoya roof is common on temples and older houses.'),
            ('Temples and shrines',
             'Buddhist temples (tera) often have a main hall, a gate and sometimes a pagoda, with incense '
             'burners in front of the hall. Shinto shrines (jinja) are marked by torii gates and often by '
             'shimenawa, thick ropes made of rice straw.'),
            ('Modern streets',
             'Japanese cities are dense, with narrow streets and small plots. Overhead power and telephone '
             'lines on concrete utility poles are everywhere, even in central districts. Vending machines on '
             'street corners and compact apartment buildings are also strong clues.'),
        ],
    },
]
