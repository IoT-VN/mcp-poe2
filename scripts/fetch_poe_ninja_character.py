#!/usr/bin/env python3
"""Fetch character data from poe.ninja URL."""

import sys
import re
import os
import asyncio
from pathlib import Path

# Set required environment variables before importing config
if not os.getenv("SECRET_KEY"):
    os.environ["SECRET_KEY"] = "dummy-secret-key-for-script-use-only"
if not os.getenv("ENCRYPTION_KEY"):
    os.environ["ENCRYPTION_KEY"] = "dummy-encryption-key-for-script-use-only"

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.poe_ninja_api import PoeNinjaAPI
from src.api.character_fetcher import CharacterFetcher


async def fetch_character_from_url(url: str):
    """Fetch character data from poe.ninja URL."""
    
    # Parse URL to extract account, character, and league
    # Format: https://poe.ninja/poe2/builds/{league}/character/{account}/{character}
    patterns = [
        r'poe\.ninja/poe2/builds/([^/]+)/character/([^/]+)/([^/?\s]+)',
        r'poe\.ninja/poe2/profile/([^/]+)/character/([^/?\s]+)',
        r'poe\.ninja/poe2/builds/character/([^/]+)/([^/?\s]+)',
        r'poe\.ninja/builds/character/([^/]+)/([^/?\s]+)',
    ]
    
    account = None
    character = None
    league = "Vaal"  # Default
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            if len(match.groups()) == 3:
                # Format with league: /builds/{league}/character/{account}/{character}
                league_slug = match.group(1)
                account = match.group(2)
                character = match.group(3)
                # Convert league slug to full name
                league_map = {
                    "vaal": "Vaal",
                    "abyss": "Abyss",
                    "dawn": "Dawn",
                    "standard": "Standard"
                }
                league = league_map.get(league_slug.lower(), league_slug.title())
            else:
                # Format without league: /character/{account}/{character}
                account = match.group(1)
                character = match.group(2)
            break
    
    if not account or not character:
        print(f"[ERROR] Could not parse URL: {url}")
        print("\nExpected formats:")
        print("  https://poe.ninja/poe2/builds/{league}/character/{account}/{character}")
        print("  https://poe.ninja/poe2/profile/{account}/character/{character}")
        return None
    
    print(f"[*] Fetching character data...")
    print(f"   Account: {account}")
    print(f"   Character: {character}")
    print(f"   League: {league}")
    print()
    
    # Use CharacterFetcher which handles both API and fallback
    fetcher = CharacterFetcher()
    
    try:
        char_data = await fetcher.get_character(account, character, league)
        
        if not char_data:
            print(f"[ERROR] Character not found or could not be fetched")
            return None
        
        print(f"[SUCCESS] Successfully fetched character data!")
        print()
        print(f"Character: {char_data.get('name', 'Unknown')}")
        print(f"Level: {char_data.get('level', 0)}")
        print(f"Class: {char_data.get('class', 'Unknown')}")
        if char_data.get('ascendancy'):
            print(f"Ascendancy: {char_data.get('ascendancy')}")
        print(f"League: {char_data.get('league', 'Unknown')}")
        print()
        
        # Display stats
        stats = char_data.get('stats', {})
        if stats:
            print("[STATS] Defensive Stats:")
            print(f"   Life: {stats.get('life', 0):,}")
            print(f"   Energy Shield: {stats.get('energy_shield', stats.get('energyShield', 0)):,}")
            print(f"   Mana: {stats.get('mana', 0):,}")
            print(f"   Spirit: {stats.get('spirit', 0):,}")
            print(f"   Armor: {stats.get('armor', stats.get('armour', 0)):,}")
            print(f"   Evasion: {stats.get('evasion', stats.get('evasionRating', 0)):,}")
            print()
            print("   Resistances:")
            print(f"   Fire: {stats.get('fire_res', stats.get('fireResistance', 0))}%")
            print(f"   Cold: {stats.get('cold_res', stats.get('coldResistance', 0))}%")
            print(f"   Lightning: {stats.get('lightning_res', stats.get('lightningResistance', 0))}%")
            print(f"   Chaos: {stats.get('chaos_res', stats.get('chaosResistance', 0))}%")
            if stats.get('effective_health_pool') or stats.get('effectiveHealthPool'):
                print()
                print(f"   Effective Health Pool: {stats.get('effective_health_pool', stats.get('effectiveHealthPool', 0)):,}")
            print()
        
        # Display items
        items = char_data.get('items', [])
        if items:
            print(f"[ITEMS] ({len(items)}):")
            for item in items[:10]:  # Show first 10
                item_name = item.get('name') or item.get('type_line', 'Unknown')
                try:
                    print(f"   - {item_name}")
                except UnicodeEncodeError:
                    # Handle encoding issues
                    print(f"   - {item_name.encode('ascii', 'ignore').decode('ascii')}")
            if len(items) > 10:
                print(f"   ... and {len(items) - 10} more")
            print()
        
        # Display skills
        skills = char_data.get('skills', [])
        if skills:
            print(f"[SKILLS] ({len(skills)}):")
            for skill in skills[:5]:  # Show first 5
                skill_name = skill.get('name') or skill.get('displayName', 'Unknown')
                print(f"   - {skill_name}")
            if len(skills) > 5:
                print(f"   ... and {len(skills) - 5} more")
            print()
        
        # Display passives
        passives = char_data.get('passives', [])
        if passives:
            print(f"[PASSIVES] Passive Tree: {len(passives)} nodes allocated")
            print()
        
        print(f"Source: {char_data.get('source', 'Unknown')}")
        
        return char_data
        
    except Exception as e:
        print(f"[ERROR] Error fetching character: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        await fetcher.close()


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python fetch_poe_ninja_character.py <poe.ninja_url>")
        print("\nExample:")
        print("  python fetch_poe_ninja_character.py https://poe.ninja/poe2/builds/vaal/character/jordanchien-0666/Fubgooner_one")
        sys.exit(1)
    
    url = sys.argv[1]
    asyncio.run(fetch_character_from_url(url))


if __name__ == "__main__":
    main()
