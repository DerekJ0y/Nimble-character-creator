# Nimble Character Forge

Run `pip install -r requirements.txt` and `python app.py`, then open http://127.0.0.1:5000.

This version imports all 30 cantrips from the supplied Word document and automatically includes all cantrips in a class's named schools at level one: Mage (Fire, Ice, Lightning), Sheperd (Radiant, Necrotic), Stormshifter (Lightning, Wind), and Songweaver (Wind plus one selected school). Other classes retain their listed abilities without adding unsupported spell schools. Songweaver's Vicious Mockery and Shadowmancer's Shadow Blast/Summon Shadows are included in the class abilities section, since they were not listed in the supplied school document.

Downloads contain the original character sheet, a companion abilities sheet, and additional cantrip pages (five cantrips per page). Text wraps and shrinks inside its box. The source spell descriptions are stored in `spells.json` and can be edited.

Note: Original code has inconsistent spelling and some class/race rule conflicts; review calculations and rules before publishing. The Flask development server is not for public production hosting.
