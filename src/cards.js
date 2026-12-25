const CARD_TYPES = [
  { name: 'Visa', pattern: /^4/, lengths: [16] },
  { name: 'Mastercard', pattern: /^(5[1-5]|2[2-7])/, lengths: [16] },
  { name: 'American Express', pattern: /^3[47]/, lengths: [15] },
  { name: 'Discover', pattern: /^6(?:011|5|22[1-9]|2[3-9]\d|2[1-9]\d{2})/, lengths: [16] },
  { name: 'JCB', pattern: /^35[2-8]\d/, lengths: [16] },
  { name: 'Diners Club', pattern: /^3(?:0[0-5]|[68])/, lengths: [14] },
  { name: 'Maestro', pattern: /^(5018|5020|5038|6304|6759|6761|6763)/, lengths: [12, 13, 14, 15, 16, 17, 18, 19] },
  { name: 'UnionPay', pattern: /^62/, lengths: [16, 17, 18, 19] },
];

const ALLOWED_PREFIXES = ['37', '34', '4', '51', '52', '53', '54', '55', '64', '65', '6011'];

export function detectCardType(number) {
  const digits = String(number).replace(/\D/g, '');
  for (const type of CARD_TYPES) {
    if (type.pattern.test(digits)) return type.name;
  }
  return 'Unknown';
}

export function isAllowedIssuer(number) {
  const digits = String(number).replace(/\D/g, '');
  return ALLOWED_PREFIXES.some(prefix => digits.startsWith(prefix));
}

function randomCvv(cardType) {
  if (cardType === 'American Express') {
    return String(Math.floor(Math.random() * 9000) + 1000);
  }
  return String(Math.floor(Math.random() * 900) + 100);
}

function luhnCheckDigit(partial) {
  const arr = partial.split('').map(Number).reverse();
  let sum = 0;
  for (let i = 0; i < arr.length; i++) {
    let num = arr[i];
    if (i % 2 === 0) {
      num *= 2;
      if (num > 9) num -= 9;
    }
    sum += num;
  }
  return (10 - (sum % 10)) % 10;
}

export function isValidPattern(pattern) {
  if (!/^[\dx]+$/i.test(pattern)) return false;
  if (pattern.length < 4) return false;
  const fixed = pattern.replace(/x/gi, '0');
  const cardType = detectCardType(fixed);
  if (cardType === 'Unknown') return false;
  const info = CARD_TYPES.find(t => t.name === cardType);
  const maxLength = Math.max(...(info?.lengths ?? [0]));
  return pattern.length <= maxLength;
}

export function generateValidCards({
  pattern,
  month,
  year,
  cvv,
  quantity = 1,
  autoGenerateMonth = false,
  autoGenerateYear = false,
  autoGenerateCvv = false,
}) {
  const cards = [];
  const cardType = detectCardType(pattern.replace(/x/gi, '0'));
  const typeInfo = CARD_TYPES.find(t => t.name === cardType);
  if (!typeInfo) return cards;

  const targetLength = typeInfo.lengths[0];
  const currentYear = new Date().getFullYear();

  for (let i = 0; i < quantity; i++) {
    let skeleton = pattern;
    if (skeleton.length < targetLength - 1) {
      skeleton = skeleton.padEnd(targetLength - 1, 'x');
    }
    while (/x/i.test(skeleton)) {
      skeleton = skeleton.replace(/x/i, String(Math.floor(Math.random() * 10)));
    }

    const checkDigit = luhnCheckDigit(skeleton);
    const pan = `${skeleton}${checkDigit}`;

    const mm = autoGenerateMonth
      ? String(Math.floor(Math.random() * 12) + 1).padStart(2, '0')
      : month;
    const yy = autoGenerateYear
      ? String(currentYear + Math.floor(Math.random() * 5))
      : year;
    const cvc = autoGenerateCvv ? randomCvv(cardType) : cvv;

    let line = pan;
    if (mm || yy || cvc) {
      line += `|${mm ?? ''}|${yy ?? ''}${cvc ? `|${cvc}` : ''}`;
    }
    cards.push(line);
  }
  return cards;
}