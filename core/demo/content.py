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

TRUE_FALSE = ['True', 'False']

# Each quiz: metadata plus ordered questions. A question with 'flag' gets a drawn flag image.
QUIZZES = [
    {
        'slug': 'european-flags',
        'title': 'European Flags',
        'description': 'Recognise national flags from across Europe, from tricolours to the Nordic cross.',
        'difficulty': 'beginner',
        'status': 'published',
        'categories': ['flags'],
        'countries': ['DE', 'NL', 'FR', 'SE', 'IS', 'NO'],
        'guide': 'understanding-nordic-flags',
        'cover_flags': ['DE', 'NL', 'FR', 'SE', 'IS'],
        'questions': [
            {
                'text': 'Which country uses the displayed flag?',
                'flag': 'DE',
                'alt': 'A flag with three horizontal bands: black, red and gold.',
                'choices': ['Germany', 'Belgium', 'Bulgaria', 'Netherlands'],
                'answer': 'Germany',
                'explanation': 'Germany\'s flag has three horizontal bands of black, red and gold. Belgium uses '
                               'the same colours, but in vertical bands, so the direction of the stripes is the clue.',
            },
            {
                'text': 'Which country uses the displayed flag?',
                'flag': 'NL',
                'alt': 'A flag with three horizontal bands: red, white and blue.',
                'choices': ['Netherlands', 'France', 'Luxembourg', 'Russia'],
                'answer': 'Netherlands',
                'explanation': 'The Dutch flag has horizontal red, white and blue bands. Luxembourg\'s flag looks '
                               'almost the same but uses a lighter sky blue, France uses vertical bands, and Russia '
                               'puts white at the top.',
            },
            {
                'text': 'Which country uses the displayed flag?',
                'flag': 'SE',
                'alt': 'A blue flag with a yellow cross shifted towards the flagpole.',
                'choices': ['Sweden', 'Finland', 'Denmark', 'Norway'],
                'answer': 'Sweden',
                'explanation': 'A yellow Nordic cross on a blue field is the flag of Sweden. It is the only Nordic '
                               'flag that uses yellow.',
            },
            {
                'text': 'Which country uses the displayed flag?',
                'flag': 'IS',
                'alt': 'A blue flag with a red cross bordered in white, shifted towards the flagpole.',
                'choices': ['Iceland', 'Norway', 'Denmark', 'Finland'],
                'answer': 'Iceland',
                'explanation': 'Iceland and Norway use the same three colours the other way round. Iceland has a '
                               'blue field with a red cross; Norway has a red field with a blue cross.',
                'points': 2,
            },
            {
                'text': 'True or false: the flag of France has three horizontal stripes.',
                'type': 'true_false',
                'choices': TRUE_FALSE,
                'answer': 'False',
                'explanation': 'The French Tricolore has three vertical bands of blue, white and red. Countries with '
                               'similar colours in horizontal stripes include the Netherlands and Luxembourg.',
            },
        ],
    },
    {
        'slug': 'world-capitals',
        'title': 'World Capitals',
        'description': 'Do you know which city is the capital? Five countries from four continents, '
                       'including a few common traps.',
        'difficulty': 'beginner',
        'status': 'published',
        'categories': ['countries-and-capitals'],
        'countries': ['NO', 'NG', 'PE', 'NL', 'IS'],
        'questions': [
            {
                'text': 'What is the capital of Norway?',
                'choices': ['Oslo', 'Bergen', 'Stockholm', 'Trondheim'],
                'answer': 'Oslo',
                'explanation': 'Oslo, at the head of the Oslofjord, is Norway\'s capital and largest city. Bergen '
                               'is the second-largest city, and Stockholm is the capital of neighbouring Sweden.',
            },
            {
                'text': 'What is the capital of Nigeria?',
                'choices': ['Abuja', 'Lagos', 'Kano', 'Ibadan'],
                'answer': 'Abuja',
                'explanation': 'Abuja is a planned city in the centre of the country that replaced Lagos as the '
                               'capital in 1991. Lagos is still Nigeria\'s largest city and main commercial centre.',
                'points': 2,
            },
            {
                'text': 'What is the capital of Peru?',
                'choices': ['Lima', 'Cusco', 'Arequipa', 'Quito'],
                'answer': 'Lima',
                'explanation': 'Lima, on the Pacific coast, was founded by the Spanish in 1535 and is Peru\'s '
                               'capital. Cusco was the capital of the Inca Empire, and Quito is the capital of Ecuador.',
            },
            {
                'text': 'True or false: Amsterdam is the capital of the Netherlands, but the government sits in The Hague.',
                'type': 'true_false',
                'choices': TRUE_FALSE,
                'answer': 'True',
                'explanation': 'Amsterdam is the constitutional capital, while the government, parliament and the '
                               'King\'s working palace are in The Hague.',
            },
            {
                'text': 'What is the capital of Iceland?',
                'choices': ['Reykjavík', 'Akureyri', 'Tórshavn', 'Oslo'],
                'answer': 'Reykjavík',
                'explanation': 'Reykjavík is the northernmost capital of a sovereign state. Akureyri is a town in '
                               'northern Iceland, and Tórshavn is the capital of the Faroe Islands.',
            },
        ],
    },
    {
        'slug': 'recognising-european-architecture',
        'title': 'Recognising European Architecture',
        'description': 'Canal houses, half-timbered towns and grand boulevards: match the building style to the country.',
        'difficulty': 'intermediate',
        'status': 'published',
        'categories': ['architecture'],
        'countries': ['NL', 'DE', 'FR'],
        'guide': 'recognising-dutch-architecture',
        'questions': [
            {
                'text': 'Which country is commonly associated with narrow, tall brick canal houses with decorative gables?',
                'choices': ['Netherlands', 'Spain', 'Greece', 'Portugal'],
                'answer': 'Netherlands',
                'explanation': 'Historic Dutch canal houses are often narrow and tall, with brick facades, large '
                               'windows and decorative gables. These characteristics are particularly associated '
                               'with cities such as Amsterdam.',
            },
            {
                'text': 'Many old Amsterdam canal houses have a beam with a hook sticking out at the top of the '
                        'facade. What was it used for?',
                'choices': [
                    'Lifting furniture and goods to the upper floors',
                    'Hanging flags on national holidays',
                    'Supporting a balcony',
                    'Holding a street lamp',
                ],
                'answer': 'Lifting furniture and goods to the upper floors',
                'explanation': 'Staircases in canal houses are narrow and steep, so goods were hoisted up the '
                               'outside and brought in through large windows. Many facades lean forward slightly '
                               'so that loads do not hit the wall.',
                'points': 2,
            },
            {
                'text': 'True or false: most of Rotterdam\'s historic centre was destroyed in May 1940, which is '
                        'one reason the city is now known for modern architecture.',
                'type': 'true_false',
                'choices': TRUE_FALSE,
                'answer': 'True',
                'explanation': 'The bombing of 14 May 1940 destroyed most of the old centre. Rotterdam was rebuilt '
                               'with modern architecture, such as the Cube Houses and the Markthal.',
            },
            {
                'text': 'Half-timbered houses, with a visible wooden frame filled in with plaster or brick, are '
                        'called "Fachwerkhäuser" in which language?',
                'choices': ['German', 'Dutch', 'French', 'Danish'],
                'answer': 'German',
                'explanation': 'Fachwerk is the German word for timber framing. Half-timbered old towns are '
                               'especially common in Germany, though the style also appears in Alsace in France, '
                               'in England and in Denmark.',
            },
            {
                'text': 'Cream-coloured stone apartment buildings with wrought-iron balconies and grey mansard '
                        'roofs, built during a major 19th-century rebuilding of the city, are typical of which city?',
                'choices': ['Paris', 'Berlin', 'Amsterdam', 'Sofia'],
                'answer': 'Paris',
                'explanation': 'These are Haussmann buildings, named after Baron Haussmann, who led the rebuilding '
                               'of Paris under Napoleon III from 1853. They line wide boulevards and have uniform '
                               'cornice lines and balconies.',
                'points': 2,
            },
        ],
    },
    {
        'slug': 'asian-writing-systems',
        'title': 'Asian Writing Systems',
        'description': 'Hangul, kana, Chinese characters or Thai script? Identify the language from a short sample.',
        'difficulty': 'intermediate',
        'status': 'published',
        'categories': ['languages'],
        'countries': ['CN', 'JP', 'KR', 'TH'],
        'guide': 'identifying-asian-writing-systems',
        'questions': [
            {
                'text': 'Which language is written here: 안녕하세요',
                'choices': ['Korean', 'Japanese', 'Chinese', 'Thai'],
                'answer': 'Korean',
                'explanation': 'Korean Hangul groups letters into square syllable blocks, and many blocks contain '
                               'circles (ㅇ) and straight lines. Circles inside square blocks are the quickest clue.',
            },
            {
                'text': 'Which language is written here: こんにちは',
                'choices': ['Japanese', 'Korean', 'Chinese', 'Thai'],
                'answer': 'Japanese',
                'explanation': 'These are hiragana, simple curvy symbols used only in Japanese. Japanese text mixes '
                               'hiragana and katakana with Chinese-derived kanji.',
            },
            {
                'text': 'Which language is written here: 你好',
                'choices': ['Chinese', 'Japanese', 'Korean', 'Thai'],
                'answer': 'Chinese',
                'explanation': 'Text made only of dense square characters, with no hiragana or katakana mixed in, '
                               'is Chinese. Japanese uses many of the same characters but almost always '
                               'alongside kana.',
                'points': 2,
            },
            {
                'text': 'Which language is written here: สวัสดี',
                'choices': ['Thai', 'Korean', 'Japanese', 'Chinese'],
                'answer': 'Thai',
                'explanation': 'Thai letters are rounded, often with a small loop at the start of the stroke, and '
                               'vowel and tone marks appear above and below the line. Words are written without spaces.',
            },
            {
                'text': 'True or false: Korean Hangul letters are combined into square syllable blocks.',
                'type': 'true_false',
                'choices': TRUE_FALSE,
                'answer': 'True',
                'explanation': 'Each Hangul block is one syllable. For example, 한 combines ㅎ (h), ㅏ (a) and ㄴ (n).',
            },
        ],
    },
    {
        'slug': 'european-road-infrastructure',
        'title': 'European Road Infrastructure',
        'description': 'Sign colours, road markings and cycle paths: the small details that tell European countries apart.',
        'difficulty': 'intermediate',
        'status': 'pending',
        'categories': ['infrastructure'],
        'countries': ['DE', 'FR', 'NO', 'NL'],
        'questions': [
            {
                'text': 'What background colour do direction signs on German motorways (Autobahnen) have?',
                'choices': ['Blue', 'Green', 'Yellow', 'Brown'],
                'answer': 'Blue',
                'explanation': 'Germany uses blue direction signs on motorways. Brown signs point to tourist '
                               'attractions.',
            },
            {
                'text': 'True or false: in Germany, direction signs on main roads that are not motorways usually '
                        'have a yellow background.',
                'type': 'true_false',
                'choices': TRUE_FALSE,
                'answer': 'True',
                'explanation': 'Signs on German federal and other main roads are yellow with black text, while '
                               'motorway signs are blue. Seeing both colours together is a strong clue for Germany.',
            },
            {
                'text': 'Motorway signs are green in Italy and Switzerland. What colour are they in France?',
                'choices': ['Blue', 'Green', 'Yellow', 'White'],
                'answer': 'Blue',
                'explanation': 'French motorways (autoroutes) use blue signs. Green signs in France mark main '
                               'non-motorway routes, and white signs are used for local destinations.',
                'points': 2,
            },
            {
                'text': 'Which of these countries uses yellow centre lines to separate traffic travelling in '
                        'opposite directions?',
                'choices': ['Norway', 'Sweden', 'Denmark', 'Germany'],
                'answer': 'Norway',
                'explanation': 'Norway marks the centre of the road with yellow lines, while Sweden, Denmark and '
                               'Germany use white. Finland also uses yellow centre lines.',
                'points': 2,
            },
            {
                'text': 'Many cycle paths in the Netherlands have a surface of which colour?',
                'choices': ['Red', 'Blue', 'Green', 'Yellow'],
                'answer': 'Red',
                'explanation': 'Dutch cycle paths are often paved with red or reddish-brown asphalt, which clearly '
                               'separates them from the road and the pavement.',
            },
        ],
    },
]
