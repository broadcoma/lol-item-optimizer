import numpy as np
import matplotlib.pyplot as plt
import sys
import json
import os

# ==========================================
# 1. CONFIGURATION & FALLBACK DATA
# ==========================================
# Specialized logic map for mechanics that can't be parsed purely from stats
PASSIVE_MAP = {
    'Yunara': {'desc': 'Q Passive: On-hits apply 3x'},
    'Zeri':   {'base_as_cap': 1.5, 'excess_as_to_ad': 0.7},
    'Jhin':   {'fixed_as': True, 'crit_dmg_reduction': 0.86},
    'Senna':  {'stack_name': 'Souls', 'apply_stacks': 'senna_logic'},
    'Kindred': {'stack_name': 'Marks', 'apply_stacks': 'kindred_logic'},
    'Smolder': {'stack_name': 'Dragon Stacks', 'apply_stacks': 'smolder_logic'},
    'Master Yi': {'double_strike': True},
    'Vayne':  {'silver_bolts': True},
    'KogMaw': {'percent_hp_on_hit': 0.05},
    'Kalista': {'ad_ratio': 0.9},
}

# Fallback database in case JSON files are missing
FALLBACK_ITEMS = {
    'infinity edge': {'stats': {'FlatPhysicalDamageMod': 80, 'FlatCritChanceMod': 0.25}, 'gold': {'total': 3600}, 'name': 'Infinity Edge'},
    'lord dominiks regards': {'stats': {'FlatPhysicalDamageMod': 35, 'FlatCritChanceMod': 0.25}, 'gold': {'total': 3000}, 'name': 'Lord Dominiks Regards'},
    'mortal reminder': {'stats': {'FlatPhysicalDamageMod': 35, 'FlatCritChanceMod': 0.25}, 'gold': {'total': 3200}, 'name': 'Mortal Reminder'},
    'kraken slayer': {'stats': {'FlatPhysicalDamageMod': 50, 'PercentAttackSpeedMod': 0.40}, 'gold': {'total': 3100}, 'name': 'Kraken Slayer'},
    'yun tal wildarrows': {'stats': {'FlatPhysicalDamageMod': 45, 'PercentAttackSpeedMod': 0.25}, 'gold': {'total': 3200}, 'name': 'Yun Tal Wildarrows'},
    'phantom dancer': {'stats': {'FlatPhysicalDamageMod': 20, 'FlatCritChanceMod': 0.25, 'PercentAttackSpeedMod': 0.30}, 'gold': {'total': 2600}, 'name': 'Phantom Dancer'},
    'blade of the ruined king': {'stats': {'FlatPhysicalDamageMod': 40, 'PercentAttackSpeedMod': 0.25}, 'gold': {'total': 3200}, 'name': 'Blade of the Ruined King'},
    'collector': {'stats': {'FlatPhysicalDamageMod': 60, 'FlatCritChanceMod': 0.25}, 'gold': {'total': 3200}, 'name': 'The Collector'},
    'bloodthirster': {'stats': {'FlatPhysicalDamageMod': 80}, 'gold': {'total': 3400}, 'name': 'Bloodthirster'},
    'runaans hurricane': {'stats': {'PercentAttackSpeedMod': 0.40, 'FlatCritChanceMod': 0.25, 'FlatMovementSpeedMod': 0.07}, 'gold': {'total': 2600}, 'name': 'Runaans Hurricane'},
    'dorans blade': {'stats': {'FlatPhysicalDamageMod': 10, 'FlatHPPoolMod': 80}, 'gold': {'total': 450, 'sell': 180}, 'name': "Doran's Blade"}
}

FALLBACK_CHAMPS = {
    'Jinx': {'stats': {'attackdamage': 59, 'attackdamageperlevel': 3.15, 'attackspeed': 0.625, 'attackspeedperlevel': 1.0, 'armor': 26, 'armorperlevel': 4.7}, 'name': 'Jinx', 'tags': ['Marksman']},
    'Zeri': {'stats': {'attackdamage': 53, 'attackdamageperlevel': 2.0, 'attackspeed': 0.658, 'attackspeedperlevel': 2.0, 'armor': 24, 'armorperlevel': 4.2}, 'name': 'Zeri', 'tags': ['Marksman']},
    'Smolder': {'stats': {'attackdamage': 57, 'attackdamageperlevel': 2.5, 'attackspeed': 0.638, 'attackspeedperlevel': 4.0}, 'name': 'Smolder', 'tags': ['Marksman']},
    'Darius': {'stats': {'attackdamage': 64, 'attackdamageperlevel': 5.0, 'attackspeed': 0.625, 'attackspeedperlevel': 1.0, 'armor': 39, 'armorperlevel': 5.2}, 'name': 'Darius', 'tags': ['Fighter']},
    'Ornn': {'stats': {'attackdamage': 69, 'attackdamageperlevel': 3.5, 'attackspeed': 0.625, 'attackspeedperlevel': 2.0, 'armor': 33, 'armorperlevel': 5.2}, 'name': 'Ornn', 'tags': ['Tank']},
}

def load_databases():
    """Loads champion and item data from JSON files or uses fallback data."""
    champs = FALLBACK_CHAMPS
    items = {}
    
    # Load Champions
    if os.path.exists('champions.json'):
        try:
            with open('champions.json', 'r', encoding='utf-8') as f:
                raw = json.load(f)
                if 'data' in raw: champs = raw['data']
        except Exception as e: print(f"[!] Error loading champions.json: {e}")

    # Load Items
    if os.path.exists('items.json'):
        try:
            with open('items.json', 'r', encoding='utf-8') as f:
                raw = json.load(f)
                data_block = raw['data'] if 'data' in raw else raw
                for k, v in data_block.items():
                    clean_name = v['name'].lower().replace("'", "").replace(".", "")
                    items[clean_name] = v
        except Exception as e: print(f"[!] Error loading items.json: {e}")
    
    # Merge/Use Fallback Items if file missing or item not found
    for k, v in FALLBACK_ITEMS.items():
        clean_name = v['name'].lower().replace("'", "").replace(".", "")
        if clean_name not in items:
            items[clean_name] = v
            
    return champs, items

CHAMPS, ITEMS = load_databases()

# ==========================================
# 2. LOGIC ENGINE
# ==========================================
def find_item(query):
    query = query.lower().replace("'", "").replace(".", "").strip()
    if query in ITEMS: return ITEMS[query]
    for k in ITEMS:
        if query in k: return ITEMS[k]
    return None

def find_champ(query):
    query = query.lower().strip()
    for k, v in CHAMPS.items():
        if k.lower() == query or v['name'].lower() == query: return v
    return None

def apply_stacks(champ_stats, stacks):
    """Applies champion-specific stacking mechanics (Senna, Kindred, Smolder)."""
    c = champ_stats.copy()
    logic = c.get('passive', {}).get('apply_stacks')
    if logic == 'senna_logic':
        c['base_ad'] += stacks * 0.75
        c['bonus_crit'] = (stacks // 20) * 0.10
    elif logic == 'kindred_logic':
        c['bonus_as_lvl'] += (0.05 * stacks)
    elif logic == 'smolder_logic':
        c['ability_bonus_dmg'] = (0.4 * stacks)
    return c

def get_stats_from_item(item_data):
    """Extracts relevant combat stats from raw item data."""
    stats = item_data.get('stats', {})
    gold = item_data.get('gold', {}).get('total', 0)
    name = item_data.get('name', 'Unknown')
    return {
        'name': name,
        'ad': stats.get('FlatPhysicalDamageMod', 0),
        'as': stats.get('PercentAttackSpeedMod', 0),
        'crit': stats.get('FlatCritChanceMod', 0),
        'hp': stats.get('FlatHPPoolMod', 0),
        'cost': gold,
        'is_ie': 'infinity edge' in name.lower(),
        'is_ldr': 'dominik' in name.lower(),
        'is_mortal': 'mortal' in name.lower(),
        'is_kraken': 'kraken' in name.lower(),
        'is_yuntal': 'yun tal' in name.lower(),
        'is_bork': 'ruined king' in name.lower(),
        'is_runaans': 'runaan' in name.lower() or 'hurricane' in name.lower()
    }

def calculate_dps_stats(champ_stats, build_items, item_options={}, bonus_ad_gold=0):
    """Calculates final AD, AS, Crit, and Pen based on base stats + items."""
    base_ad = champ_stats['base_ad']
    base_as = champ_stats['base_as']
    bonus_as_lvl = champ_stats['bonus_as_lvl']
    
    item_ad = bonus_ad_gold
    item_as = 0
    crit = champ_stats.get('bonus_crit', 0)
    pen_percent = 0
    crit_dmg = 1.75
    passives = []
    
    for item in build_items:
        s = get_stats_from_item(item)
        item_ad += s['ad']
        item_as += s['as']
        crit += s['crit']
        
        if s['is_ie']: crit_dmg = 2.25
        if s['is_ldr']: pen_percent = max(pen_percent, 0.40)
        if s['is_mortal']: pen_percent = max(pen_percent, 0.30)
        if s['is_kraken']: passives.append('kraken')
        if s['is_bork']: passives.append('bork')
        if s['is_runaans']: passives.append('runaans')
        
        # Yun Tal Logic (Crit Stacking + Flurry)
        if s['is_yuntal']: 
            passives.append('yuntal')
            item_as += 0.30  # Flurry Passive
            stack_val = item_options.get('yuntal_stacks', 25) 
            crit += (stack_val * 0.01)

    total_ad = base_ad + item_ad
    crit = min(1.0, crit)
    current_as = base_as * (1 + bonus_as_lvl + item_as)
    if current_as > 2.5: current_as = 2.5
    
    return {
        'total_ad': total_ad, 'as': current_as, 'crit': crit, 
        'pen': pen_percent, 'crit_dmg': crit_dmg, 'passives': passives
    }

def simulate_timeline(champ_data, inv, item_to_add, item_opts, armor, hp, duration=10, bonus_ad=0):
    """Simulates a 10s fight frame-by-frame to capture ramp-up and on-hit procs."""
    stats = calculate_dps_stats(champ_data, inv + [item_to_add], item_opts, bonus_ad)
    time_step = 1 / stats['as']
    current_time = 0
    current_hp = hp
    total_damage = 0
    times, damages = [0], [0]
    passive_state = {}
    
    ability_dps = champ_data.get('ability_bonus_dmg', 0)
    runaan_targets = item_opts.get('runaan_targets', 0)
    
    while current_time <= duration:
        current_time += time_step
        if current_time > duration: break
        
        eff_armor = armor * (1 - stats['pen'])
        mitigation = 100 / (100 + eff_armor)
        
        # Base Hit Calculation
        base_hit = (stats['total_ad'] * (1 - stats['crit'])) + (stats['total_ad'] * stats['crit'] * stats['crit_dmg'])
        on_hit = 0
        
        # Kraken Slayer (Every 3rd hit)
        if 'kraken' in stats['passives']:
            passive_state['k_stack'] = passive_state.get('k_stack', 0) + 1
            if passive_state['k_stack'] >= 3:
                on_hit += 150 + 0.6 * stats['total_ad']
                passive_state['k_stack'] = 0
        
        # BoRK (% Current HP)
        if 'bork' in stats['passives']:
            on_hit += max(15, current_hp * 0.09)

        # Apply Damage to Primary Target
        damage_event = (base_hit + on_hit) * mitigation
        
        # Runaan's Hurricane Logic (Secondary Targets)
        if 'runaans' in stats['passives'] and runaan_targets > 0:
            bolt_phys = (stats['total_ad'] * 0.40 * (1 - stats['crit'])) + (stats['total_ad'] * 0.40 * stats['crit'] * stats['crit_dmg'])
            bolt_on_hit = 0
            if 'bork' in stats['passives']: bolt_on_hit += max(15, current_hp * 0.09)
            damage_event += (bolt_phys + bolt_on_hit) * mitigation * runaan_targets

        damage_event += (ability_dps * time_step) 

        total_damage += damage_event
        current_hp -= damage_event
        
        times.append(current_time)
        damages.append(total_damage)
        
    avg_dps = total_damage / duration
    return times, damages, avg_dps

def calculate_avg_dps(champ_data, inv, item_to_add, item_opts, armor, bonus_ad=0, hp=2000):
    """Calculates theoretical average DPS for graphing."""
    stats = calculate_dps_stats(champ_data, inv + [item_to_add], item_opts, bonus_ad)
    eff_armor = armor * (1 - stats['pen'])
    mit = 100 / (100 + eff_armor)
    
    base_dps = ((stats['total_ad'] * (1 - stats['crit'])) + (stats['total_ad'] * stats['crit'] * stats['crit_dmg'])) * stats['as'] * mit
    
    passive_dps = 0
    if 'kraken' in stats['passives']: passive_dps += (150 + 0.6 * stats['total_ad']) / 3 * stats['as'] * mit
    if 'bork' in stats['passives']: passive_dps += (hp * 0.75 * 0.09) * stats['as'] * mit
    passive_dps += champ_data.get('ability_bonus_dmg', 0)
    
    runaan_targets = item_opts.get('runaan_targets', 0)
    if 'runaans' in stats['passives'] and runaan_targets > 0:
        bolt_dps = ((stats['total_ad'] * 0.40 * (1 - stats['crit'])) + (stats['total_ad'] * 0.40 * stats['crit'] * stats['crit_dmg'])) * stats['as'] * mit
        if 'bork' in stats['passives']: bolt_dps += (hp * 0.75 * 0.09) * stats['as'] * mit
        passive_dps += (bolt_dps * runaan_targets)

    return base_dps + passive_dps

# --- Context Helpers ---
def calculate_class_armor_avgs():
    data = {'Marksman': [], 'Fighter': [], 'Tank': []}
    for k, v in CHAMPS.items():
        stats = v.get('stats', {})
        tags = v.get('tags', [])
        base = stats.get('armor', 30)
        growth = stats.get('armorperlevel', 4.0)
        lvl18_armor = base + (growth * 17)
        if 'Marksman' in tags: data['Marksman'].append(lvl18_armor)
        elif 'Tank' in tags: data['Tank'].append(lvl18_armor)
        elif 'Fighter' in tags: data['Fighter'].append(lvl18_armor)
    results = {}
    if data['Marksman']: results['ADC'] = sum(data['Marksman'])/len(data['Marksman'])
    if data['Fighter']: results['Bruiser'] = sum(data['Fighter'])/len(data['Fighter'])
    if data['Tank']: results['Tank'] = sum(data['Tank'])/len(data['Tank'])
    return results

def get_level_for_armor(armor_val, archetype_name='Darius'):
    c = find_champ(archetype_name)
    if not c: c = find_champ('Jinx')
    stats = c['stats']
    base = stats.get('armor', 30)
    growth = stats.get('armorperlevel', 4.0)
    lvl = ((armor_val - base) / growth) + 1
    return lvl

def analyze_dorans(current_gold):
    """Calculates efficiency of selling Doran's Blade."""
    d_stats = {'ad': 10, 'hp': 80, 'ls': 2.5}
    # Gold Values (Approx S14/S15)
    vals = {'ad': 35, 'hp': 2.67, 'ls': 53.5} 
    
    total_val = (d_stats['ad']*vals['ad']) + (d_stats['hp']*vals['hp']) + (d_stats['ls']*vals['ls'])
    sell_price = 180
    net_loss = total_val - sell_price
    
    print("\n" + "-"*30)
    print(f"Doran's Blade Analysis:")
    print(f" -> Stat Value: {int(total_val)}g")
    print(f" -> Sell Price: {sell_price}g")
    print(f" -> Net Power Loss: {int(net_loss)}g")
    print("-" * 30)
    if current_gold + sell_price >= 1300: # Example BF Sword threshold
        print("RECOMMENDATION: Sell ONLY if it completes a Legendary Item (e.g. Infinity Edge)")
        print("or a major component (B.F. Sword) that you cannot afford otherwise.")
    else:
        print("RECOMMENDATION: HOLD. Do not sell for small components.")
    print("-" * 30 + "\n")

# ==========================================
# 3. USER INTERFACE
# ==========================================
def smart_input(p):
    v = input(f"{p} (undo/stop): ").strip()
    if v.lower() == 'stop': sys.exit()
    return v

def run_interface():
    step = 0
    data = {'inventory': [], 'options': {}}
    
    print("Welcome to the LoL Item Optimizer Engine.")
    
    while True:
        print("\n" + "="*50)
        # STEP 1: CHAMPION SELECTION
        if step == 0:
            print("STEP 1: SELECT CHAMPION")
            inp = smart_input("Enter Name")
            if inp.lower() == 'undo': continue
            c = find_champ(inp)
            if c:
                lvl = 13
                base = c['stats']
                ad = base.get('attackdamage', 60) + (base.get('attackdamageperlevel', 3) * (lvl-1))
                asy = base.get('attackspeed', 0.625)
                as_growth = (base.get('attackspeedperlevel', 2.0)/100) * (lvl-1)
                tags = c.get('tags', [])
                rtype = 'melee' if 'Fighter' in tags or 'Assassin' in tags else 'ranged'
                
                passive = PASSIVE_MAP.get(c['name'], {'on_hit_multiplier': 1.0})
                champ_data = {
                    'name': c['name'], 'base_ad': ad, 'base_as': asy, 
                    'bonus_as_lvl': as_growth, 'range': rtype,
                    'passive': passive
                }
                
                if 'stack_name' in passive:
                    try:
                        s_in = smart_input(f"Enter {passive['stack_name']} Amount")
                        if s_in.isdigit():
                            stacks = int(s_in)
                            champ_data = apply_stacks(champ_data, stacks)
                    except: pass
                
                data['ally'] = champ_data
                print(f"-> Selected: {c['name']} (Lvl {lvl} Base)")
                step = 1
            else: print("(!) Champion not found.")

        # STEP 2: INVENTORY
        elif step == 1:
            print("\nSTEP 2: INVENTORY")
            print(f"Current: {[x['name'] for x in data['inventory']]}")
            inp = smart_input("Add Item (or 'done')")
            if inp.lower() == 'undo': step = 0; continue
            if inp.lower() == 'done': step = 2; continue
            if inp.lower() == 'clear': data['inventory'] = []; continue
            it = find_item(inp)
            if it: data['inventory'].append(it); print(f"-> Added {it['name']}")
            else: print("(!) Not found.")

        # STEP 3: COMPARE
        elif step == 2:
            print("\nSTEP 3: COMPARE ITEMS")
            i1 = smart_input("Item A")
            if i1.lower() == 'undo': step = 1; continue
            it1 = find_item(i1)
            if not it1: print("(!) Not found."); continue
            
            i2 = smart_input("Item B")
            it2 = find_item(i2)
            if not it2: print("(!) Not found."); continue
            
            data['item_a'] = it1; data['item_b'] = it2
            data['options'] = {}
            
            # Contextual Prompts
            if 'yun tal' in it1['name'].lower() or 'yun tal' in it2['name'].lower():
                print("\n[!] Yun Tal Detected")
                try:
                    s_in = smart_input("Enter 'Practice' Crit Stacks (0-25)")
                    if s_in.isdigit(): data['options']['yuntal_stacks'] = int(s_in)
                    else: data['options']['yuntal_stacks'] = 25
                except: data['options']['yuntal_stacks'] = 25
            
            if 'runaan' in it1['name'].lower() or 'runaan' in it2['name'].lower():
                print("\n[!] Runaan's Detected")
                try:
                    r_in = smart_input("Enter Secondary Targets (0-2)")
                    if r_in.isdigit(): data['options']['runaan_targets'] = int(r_in)
                    else: data['options']['runaan_targets'] = 0
                except: data['options']['runaan_targets'] = 0

            step = 3

        # STEP 4: VISUALIZE
        elif step == 3:
            print("\nSTEP 4: SELECT MODE")
            print("1. DPS vs Armor (Efficiency Analysis)")
            print("2. Healing Breakpoint (Anti-Heal)")
            print("3. HP Breakpoint (BoRK/Cut Down)")
            print("4. DPS Race (10s Combat Sim)")
            print("5. Value Analysis (Doran's Sell Logic)")
            inp = smart_input("Choice")
            if inp.lower() == 'undo': step = 2; continue
            
            if inp == '5':
                analyze_dorans(0)
                continue

            if inp in ['1', '2', '3', '4']:
                plot_result(data, inp)
                fin = smart_input("Graph Closed. 'undo' to change mode, 'new' to restart")
                if fin == 'undo': step = 3
                else: step = 0; data['inventory'] = []

def on_click(event):
    manager = plt.get_current_fig_manager()
    if manager.toolbar.mode != '': return
    if event.inaxes is not None or event.name == 'button_press_event':
        plt.close(event.canvas.figure)

def plot_result(data, mode):
    ally = data['ally']
    inv = data['inventory']
    ia, ib = data['item_a'], data['item_b']
    opts = data['options']
    
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(14, 7))
    fig.canvas.mpl_connect('button_press_event', on_click)
    
    if mode == '1': 
        ax = np.linspace(50, 350, 100)
        ya, yb = [], []
        for x in ax:
            ya.append(calculate_avg_dps(ally, inv, ia, opts, x))
            yb.append(calculate_avg_dps(ally, inv, ib, opts, x))
        plt.plot(ax, ya, '#e67e22', label=ia['name'])
        plt.plot(ax, yb, '#3498db', label=ib['name'])
        
        # Context Indicators
        avgs = calculate_class_armor_avgs()
        colors = {'ADC': 'gray', 'Bruiser': 'orange', 'Tank': 'red'}
        y_low = min(min(ya), min(yb))
        
        for cls, val in avgs.items():
            if 50 <= val <= 350:
                plt.axvline(x=val, color=colors.get(cls, 'white'), linestyle=':', alpha=0.5)
                plt.text(val + 2, y_low * 1.05, f"Avg Lvl 18 {cls}\n({int(val)} Armor)", 
                         color=colors.get(cls, 'white'), fontsize=8, rotation=90)

        # Breakpoint Intersection
        idx = np.argwhere(np.diff(np.sign(np.array(yb)-np.array(ya)))).flatten()
        if len(idx): 
             cross = ax[idx[0]]
             lvl = get_level_for_armor(cross, 'Darius')
             label_txt = f"BP: {int(cross)} Armor"
             if lvl <= 18: label_txt += f"\n(≈ Lvl {int(lvl)} Bruiser)"
             else: label_txt += f"\n(Requires Items)"
             plt.axvline(cross, color='white', linestyle='--')
             plt.text(cross + 5, (min(ya)+max(ya))/2, label_txt, color='white', fontweight='bold', bbox=dict(facecolor='black', alpha=0.7))

        plt.title("DPS vs Armor (Click to Close)"); plt.xlabel("Armor"); plt.ylabel("DPS")

    elif mode == '2':
        arm = 120
        d1 = calculate_avg_dps(ally, inv, ia, opts, arm)
        d2 = calculate_avg_dps(ally, inv, ib, opts, arm)
        t1, t2 = d1*5, d2*5 
        hx = np.linspace(0, 3000, 100)
        gwa = 0.40 if 'mortal' in ia['name'].lower() else 0
        gwb = 0.40 if 'mortal' in ib['name'].lower() else 0
        c1 = t1 + (hx * gwa)
        c2 = t2 + (hx * gwb)
        plt.plot(hx, c1, '#e67e22', label=f"{ia['name']} (GW {gwa})")
        plt.plot(hx, c2, '#3498db', label=f"{ib['name']} (GW {gwb})")
        
        benchmarks = [(300, "Potion", "gray"), (800, "Lifesteal", "orange"), (1500, "Soraka/Mundo", "red")]
        for val, label, col in benchmarks:
            plt.axvline(x=val, color=col, linestyle=':', alpha=0.6)
            plt.text(val + 20, min(c1)*1.02, label, color=col, rotation=90)
            
        plt.title("Healing BP (Click to Close)"); plt.xlabel("Healing (5s)"); plt.ylabel("Value Generated")

    elif mode == '3':
        arm = 100
        hpx = np.linspace(500, 5000, 100)
        ya, yb = [], []
        for h in hpx:
            ya.append(calculate_avg_dps(ally, inv, ia, opts, arm, hp=h))
            yb.append(calculate_avg_dps(ally, inv, ib, opts, arm, hp=h))
        plt.plot(hpx, ya, '#e67e22', label=ia['name'])
        plt.plot(hpx, yb, '#3498db', label=ib['name'])
        plt.title("HP Breakpoint (Click to Close)"); plt.xlabel("Enemy HP"); plt.ylabel("DPS")

    elif mode == '4':
        target_arm = 100
        target_hp = 3000
        ta, da, dps_a = simulate_timeline(ally, inv, ia, opts, target_arm, target_hp, 10)
        tb, db, dps_b = simulate_timeline(ally, inv, ib, opts, target_arm, target_hp, 10)
        
        print("\n" + "-"*40)
        print(f"DPS REPORT (Target: {target_arm} Armor, {target_hp} HP)")
        print(f" 1. {ia['name']}: {int(dps_a)} DPS")
        print(f" 2. {ib['name']}: {int(dps_b)} DPS")
        print("-" * 40)
        
        plt.plot(ta, da, '#e67e22', label=f"{ia['name']} (~{int(dps_a)} DPS)")
        plt.plot(tb, db, '#3498db', label=f"{ib['name']} (~{int(dps_b)} DPS)")
        plt.title("DPS Race (Click to Close)"); plt.xlabel("Time (s)"); plt.ylabel("Total Damage")

    plt.legend(); plt.grid(True, alpha=0.2); plt.tight_layout(); plt.show()

if __name__ == "__main__":
    try: run_interface()
    except KeyboardInterrupt: print("\n[!] Exit.")