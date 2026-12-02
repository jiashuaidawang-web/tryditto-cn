import type { Lang } from '../i18n/lang';

const PREDICATES: Record<string, { zh: string; en: string }> = {
  'persona.is_student': { zh: '是否在校', en: 'Student status' },
  'persona.display_name': { zh: '你的名字', en: 'Your name' },
  'persona.gender': { zh: '你的性别', en: 'Your gender' },
  'persona.birthday': { zh: '生日', en: 'Birthday' },
  'persona.school_year': { zh: '年级', en: 'School year' },
  'persona.education_level': { zh: '学历', en: 'Education' },
  'persona.height_cm': { zh: '身高', en: 'Height' },
  'persona.location_area': { zh: '所在区域', en: 'Area' },
  'taste.self_hobbies': { zh: '你的兴趣爱好', en: 'Your hobbies' },
  'taste.cooking_style': { zh: '你的烹饪偏好', en: 'Cooking style' },
  'taste.music_sound': { zh: '你喜欢的音乐', en: 'Music you like' },
  'taste.travel_style': { zh: '你的旅行偏好', en: 'Travel style' },
  'taste.reading_genres': { zh: '你的阅读偏好', en: 'Reading' },
  'taste.gym_style': { zh: '你的运动方式', en: 'Training style' },
  'taste.gaming_genres': { zh: '你玩的游戏', en: 'Games' },
  'taste.movies_content': { zh: '你看的影视', en: 'Films and shows' },
  'taste.art_mediums': { zh: '你的艺术偏好', en: 'Art' },
  'taste.expected_gender': { zh: '希望认识的性别', en: 'Gender you hope to meet' },
  'taste.expected_age_range': { zh: '希望的年龄范围', en: 'Preferred age range' },
  'taste.expected_height_range': { zh: '希望的身高范围', en: 'Preferred height range' },
  'taste.first_date_budget': { zh: '首次约会预算', en: 'First-date budget' },
  'taste.education_importance': { zh: '学历对你的重要程度', en: 'How much education matters' },
  'intent.relationship_looking': { zh: '你希望的关系', en: 'Relationship you want' },
  'matching.style': { zh: '匹配方式', en: 'Matching style' },
  'boundary.dealbreakers_text': { zh: '不能接受的事', en: 'Hard boundaries' },
  'persona.occupation': { zh: '职业', en: 'Occupation' },
};

const QUESTIONS: Record<string, { zh: string; en: string }> = {
  isStudent: { zh: '是否在校', en: 'Student status' },
  name: { zh: '名字', en: 'Name' },
  gender: { zh: '性别', en: 'Gender' },
  expectedGender: { zh: '希望认识的性别', en: 'Gender you hope to meet' },
  birthday: { zh: '生日', en: 'Birthday' },
  hobbies: { zh: '兴趣爱好', en: 'Hobbies' },
  musicSound: { zh: '音乐', en: 'Music' },
  firstDateBudget: { zh: '首次约会预算', en: 'First-date budget' },
  relationshipLooking: { zh: '希望的关系', en: 'Relationship' },
  matchingStyle: { zh: '匹配方式', en: 'Matching style' },
  dealbreakers: { zh: '不能接受的事', en: 'Hard boundaries' },
  occupation: { zh: '职业', en: 'Occupation' },
};

const TOKENS: Record<string, { zh: string; en: string }> = {
  yes: { zh: '是', en: 'Yes' },
  no: { zh: '否', en: 'No' },
  man: { zh: '男', en: 'Man' },
  woman: { zh: '女', en: 'Woman' },
  women: { zh: '女性', en: 'Women' },
  men: { zh: '男性', en: 'Men' },
  music: { zh: '音乐', en: 'Music' },
  reading: { zh: '阅读', en: 'Reading' },
  cooking: { zh: '烹饪', en: 'Cooking' },
  travel: { zh: '旅行', en: 'Travel' },
  indie: { zh: '独立音乐', en: 'Indie' },
  '20to50': { zh: '20到50', en: '20 to 50' },
  '100plus': { zh: '100以上', en: '100 or more' },
  noPref: { zh: '无偏好', en: 'No preference' },
  serious: { zh: '认真交往', en: 'A serious relationship' },
  steady: { zh: '稳定匹配', en: 'Steady matching' },
};

export function predicateTitle(predicate: string, lang: Lang): string {
  const row = PREDICATES[predicate];
  if (row) return row[lang];
  return lang === 'zh' ? '一项关于你的了解' : 'Something about you';
}

export function questionTitle(questionId: string | undefined, lang: Lang): string {
  if (!questionId) return lang === 'zh' ? '问卷' : 'Questionnaire';
  const row = QUESTIONS[questionId];
  if (row) return row[lang];
  return lang === 'zh' ? '问卷回答' : 'Questionnaire answer';
}

export function lifecycleLabel(state: string | undefined, lang: Lang): string | null {
  if (!state || state === 'ACTIVE') return lang === 'zh' ? '当前有效' : 'Current';
  if (state === 'SUPERSEDED') return lang === 'zh' ? '已被替代' : 'Superseded';
  if (state === 'REVOKED') return lang === 'zh' ? '已撤回' : 'Revoked';
  if (state === 'EXPIRED') return lang === 'zh' ? '已过期' : 'Expired';
  return null;
}

export function summarizeValue(value: unknown, valueStatus: string | undefined, lang: Lang): string {
  if (valueStatus === 'NO_PREFERENCE') {
    return lang === 'zh' ? '你尚未明确表达这项偏好' : 'You have not stated a specific preference';
  }
  if (valueStatus === 'UNKNOWN' || valueStatus === 'WITHHELD' || valueStatus === 'UNDETERMINED') {
    return lang === 'zh' ? '这项还未知或未披露' : 'Still unknown or withheld';
  }
  const parsed = unwrap(value);
  if (parsed == null || parsed === '') {
    return lang === 'zh' ? '尚未填写具体值' : 'No specific value yet';
  }
  if (Array.isArray(parsed)) {
    const parts = parsed.map((item) => tokenLabel(String(item), lang)).filter(Boolean);
    return parts.join(lang === 'zh' ? '、' : ', ') || (lang === 'zh' ? '已记录' : 'Recorded');
  }
  if (typeof parsed === 'object') {
    return lang === 'zh' ? '已记录一项偏好' : 'A preference is recorded';
  }
  return tokenLabel(String(parsed), lang);
}

function unwrap(value: unknown): unknown {
  if (typeof value !== 'string') return value;
  const text = value.trim();
  if (!text) return '';
  if (text.startsWith('[') || text.startsWith('{') || text.startsWith('"')) {
    try {
      return JSON.parse(text) as unknown;
    } catch {
      return text;
    }
  }
  return text;
}

function tokenLabel(token: string, lang: Lang): string {
  const row = TOKENS[token];
  if (row) return row[lang];
  return token;
}
