export interface ColumnDef {
  key: string
  aliases: string[]
  title: string
  description: string
  autoSelect: boolean
}

export interface ColumnInfo extends ColumnDef {
  originalKey: string
  known: boolean
}

export const COLUMNS: ColumnDef[] = [
  {
    key: 'title',
    aliases: ['title', 'product_name', 'name'],
    title: 'Product Title',
    description: 'The main display name of the product as shown across all store pages.',
    autoSelect: true,
  },
  {
    key: 'body_html',
    aliases: ['body_html', 'description', 'product_description', 'body', 'content'],
    title: 'Product Description',
    description: 'Full rich-text description including features, benefits, and specifications.',
    autoSelect: true,
  },
  {
    key: 'short_description',
    aliases: ['short_description', 'excerpt', 'summary'],
    title: 'Short Description',
    description: 'Brief teaser shown in search results, product cards, and social previews.',
    autoSelect: true,
  },
  {
    key: 'seo_title',
    aliases: ['seo_title', 'meta_title', 'meta_global_title_tag'],
    title: 'SEO Title',
    description: 'The HTML title tag used by search engines and displayed in browser tabs.',
    autoSelect: true,
  },
  {
    key: 'seo_description',
    aliases: ['seo_description', 'meta_description', 'meta_global_description_tag'],
    title: 'SEO Description',
    description: 'Meta description snippet shown beneath your page title in search results.',
    autoSelect: true,
  },
  {
    key: 'webcatchline',
    aliases: ['webcatchline', 'catchline', 'tagline', 'marketing_tagline'],
    title: 'Marketing Tagline',
    description: 'Short promotional line shown in product listings and category pages.',
    autoSelect: true,
  },
  {
    key: 'image_alt_text',
    aliases: ['image_alt_text', 'image_alt', 'alt_text', 'variant_image_alt'],
    title: 'Image Alt Text',
    description: 'Accessibility and SEO description for product images.',
    autoSelect: true,
  },
  {
    key: 'features',
    aliases: ['features', 'key_features', 'highlights', 'bullet_points'],
    title: 'Key Features',
    description: 'Bullet-point highlights of the most important product attributes.',
    autoSelect: true,
  },
  {
    key: 'tags',
    aliases: ['tags', 'keywords', 'labels'],
    title: 'Tags',
    description: 'Comma-separated tags used for filtering and product discovery.',
    autoSelect: true,
  },
  {
    key: 'vendor',
    aliases: ['vendor', 'brand_name', 'brand', 'manufacturer'],
    title: 'Vendor / Brand',
    description: 'The brand or manufacturer name. May not need translation depending on brand guidelines.',
    autoSelect: false,
  },
  {
    key: 'type',
    aliases: ['type', 'product_type', 'category', 'category_name'],
    title: 'Product Type',
    description: 'Category or product type used for collection filtering and navigation.',
    autoSelect: false,
  },
  {
    key: 'handle',
    aliases: ['handle', 'slug', 'url_key', 'url_slug'],
    title: 'URL Handle',
    description: 'URL-friendly identifier used in the product page path. Usually kept in source language.',
    autoSelect: false,
  },
  {
    key: 'variant_sku',
    aliases: ['variant_sku', 'sku'],
    title: 'SKU',
    description: 'Stock Keeping Unit — a unique identifier. Technical code, should not be translated.',
    autoSelect: false,
  },
  {
    key: 'variant_price',
    aliases: ['variant_price', 'price', 'regular_price', 'sale_price'],
    title: 'Price',
    description: 'Variant sale price. Numeric field — not subject to translation.',
    autoSelect: false,
  },
  {
    key: 'stock',
    aliases: ['stock', 'stock_quantity', 'variant_inventory_qty', 'quantity', 'qty'],
    title: 'Stock Quantity',
    description: 'Current inventory count. Numeric field — not translated.',
    autoSelect: false,
  },
  {
    key: 'weight',
    aliases: ['weight', 'variant_weight'],
    title: 'Weight',
    description: 'Product weight for shipping calculations. Numeric field — not translated.',
    autoSelect: false,
  },
  {
    key: 'published',
    aliases: ['published', 'status', 'visibility', 'active'],
    title: 'Published Status',
    description: 'Whether the product is visible in the storefront.',
    autoSelect: false,
  },
]

export const getColumnInfo = (headerKey: string): ColumnInfo => {
  const lower = headerKey.toLowerCase().trim()
  const match = COLUMNS.find(col => col.key === lower || col.aliases.includes(lower))
  if (match) return { ...match, originalKey: headerKey, known: true }
  return {
    key: lower,
    aliases: [lower],
    title: headerKey.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()),
    description: 'Detected from your CSV. Review whether this field needs translation.',
    autoSelect: false,
    originalKey: headerKey,
    known: false,
  }
}
