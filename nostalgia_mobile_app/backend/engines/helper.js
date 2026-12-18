#!/usr/bin/env node
/**
 * Manish The Tech Nostalgia Cartoon Studio — Helper CLI v1.0
 * Entropy seed generator for 100% diverse childhood cartoon hidden-truth stories.
 */

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith("--")) {
        args[key] = next;
        i++;
      } else {
        args[key] = true;
      }
    } else {
      args._.push(a);
    }
  }
  return args;
}

function getCanvas(aspect) {
  const norm = String(aspect || "9:16").trim().toLowerCase();
  if (["16:9", "horizontal", "long", "landscape", "youtube"].includes(norm)) {
    return { aspect: "16:9", width: 1920, height: 1080, isVertical: false };
  }
  return { aspect: "9:16", width: 1080, height: 1920, isVertical: true };
}

function cmdEntropySeed() {
  const universes = [
    "Doraemon (Nobita, Gian, Suneo, Shizuka, Dekisugi, Doraemon)",
    "Shinchan (Bo-Chan, Kazama, Masao, Nani, Shiro, Hiroshi, Misae)",
    "Oggy and the Cockroaches (Oggy, Jack, Bob, Paplu, Jhaplu, Taplu)",
    "Tom & Jerry (Tom, Jerry, Spike, Tyke, Butch)",
    "Ninja Hattori (Amara/Kemumaki, Kiyo, Kenichi, Hattori, Shinzo)",
    "Chhota Bheem (Kalia, Dholu-Bholu, Raju, Jaggu, Chutki, Indumati)",
    "Pokémon (Ash, Pikachu, Team Rocket Jessie-James-Meowth, Brock)",
    "Courage the Cowardly Dog (Courage, Muriel, Eustace)",
    "Ben 10 (Grandpa Max, Ben, Gwen, Kevin)",
    "Mr. Bean Animated (Mr. Bean, Teddy, Irma, Scrapper)",
    "Motu Patlu (Dr. Jhatka, Ghasitaram, John the Don, Chingam)",
    "Perman / Kiteretsu (Perman, Booby, Korosuke, Buta Gorilla)"
  ];

  const emotionalAngles = [
    "Misunderstood Villain Who Was Actually Lonely",
    "Secret Sacrifice Without Ever Taking Credit",
    "Pretending To Lose So A Best Friend Stays",
    "Quiet Kid Carrying Hidden Family Responsibility",
    "Noisy Rivalry That Kept An Empty House Alive",
    "Unspoken Gratitude From A Stormy Past Night",
    "Why The Underdog Won The Purest Heart",
    "Silent Protector Who Took Every Hit For Friends",
    "The Childhood Prop/Note That Proved True Loyalty"
  ];

  const visualMoods = [
    "Bright Daylight Sky -> Rainy Twilight -> Golden Sunset Loop",
    "Warm Pastel Interior -> Stormy Rain Flashback -> Morning Sun",
    "Sunny Schoolyard -> Dusk Embankment -> Starry Window Glow"
  ];

  const seed = Math.floor(Math.random() * 900000) + 100000;
  const pick = (arr, n) => {
    const copy = [...arr];
    const out = [];
    for (let i = 0; i < n && copy.length > 0; i++) {
      const idx = Math.floor(Math.random() * copy.length);
      out.push(copy.splice(idx, 1)[0]);
    }
    return out;
  };

  console.log(JSON.stringify({
    seed,
    suggested_universes: pick(universes, 9),
    emotional_angles: pick(emotionalAngles, 9),
    visual_moods: visualMoods
  }, null, 2));
}

const args = parseArgs(process.argv);
if (args["entropy-seed"]) {
  cmdEntropySeed();
} else if (args["canvas"]) {
  console.log(JSON.stringify(getCanvas(args["canvas"])));
} else {
  console.log("Usage: node helper.js --entropy-seed | --canvas 9:16|16:9");
}
