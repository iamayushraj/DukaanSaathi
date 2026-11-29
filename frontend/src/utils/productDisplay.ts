import type { TFunction } from 'i18next';

const CANONICAL_PRODUCT_KEYS = new Set([
  'Sugar',
  'Rice',
  'Wheat Flour',
  'Cooking Oil',
  'Biscuits',
  'Milk',
  'Tea',
  'Salt',
  'Dal',
  'Soap',
  'Turmeric Powder',
  'Chilli Powder',
  'Cumin Seeds',
  'Ghee',
  'Butter',
  'Namkeen',
  'Potato Chips',
  'Coffee',
  'Cold Drink',
  'Hair Oil',
  'Shampoo',
  'Detergent Powder',
  'Dishwash Bar',
  'Notebook',
  'Pen',
]);

const CANONICAL_CATEGORY_KEYS = new Set([
  'Grocery',
  'Snacks',
  'Dairy',
  'Beverages',
  'Personal Care',
  'Household',
  'Stationery',
  'General',
]);

const CANONICAL_UNIT_KEYS = new Set([
  'kg',
  'g',
  'litre',
  'ml',
  'packets',
  'pieces',
  'dozen',
  'box',
]);

export const STANDARD_CATEGORIES = Array.from(CANONICAL_CATEGORY_KEYS);
export const STANDARD_UNITS = Array.from(CANONICAL_UNIT_KEYS);

export function getLocalizedProductName(name: string | null | undefined, t: TFunction): string {
  if (!name) return '';
  if (CANONICAL_PRODUCT_KEYS.has(name)) {
    return t(`products.${name}`, { defaultValue: name });
  }
  return name;
}

export function getLocalizedCategory(category: string | null | undefined, t: TFunction): string {
  if (!category) return '—';
  if (CANONICAL_CATEGORY_KEYS.has(category)) {
    return t(`categories.${category}`, { defaultValue: category });
  }
  return category;
}

export function getLocalizedUnit(unit: string | null | undefined, t: TFunction): string {
  if (!unit) return '';
  if (CANONICAL_UNIT_KEYS.has(unit)) {
    return t(`units.${unit}`, { defaultValue: unit });
  }
  return unit;
}

const SORTED_CANONICAL_PRODUCTS = Array.from(CANONICAL_PRODUCT_KEYS).sort(
  (a, b) => b.length - a.length,
);

export function localizeProductSummary(summary: string | null | undefined, t: TFunction): string {
  if (!summary) return '—';
  let result = summary;
  for (const name of SORTED_CANONICAL_PRODUCTS) {
    const localized = getLocalizedProductName(name, t);
    if (localized && localized !== name) {
      const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      result = result.replace(new RegExp(`\\b${escaped}\\b`, 'g'), localized);
    }
  }
  return result;
}
