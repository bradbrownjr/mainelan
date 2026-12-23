// Synchronet expects CP437 from a door and converts it for callers with UTF-8 terminals.
// LORD.ts writes UTF-8.
import * as cp437 from '/opt/lordts/game/src/util/CP437.ts';

const { unicodeToCp437 } = cp437.unicodeToCp437 ? cp437 : cp437.default;
const write = process.stdout.write.bind(process.stdout);
process.stdout.write = (text, ...rest) =>
    write(typeof text === 'string' ? Buffer.from(unicodeToCp437(text), 'latin1') : text, ...rest);
