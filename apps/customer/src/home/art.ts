import type { ImageSourcePropType } from 'react-native';
import { guessCategoryIconName } from '@lelelolo/types';

// The starting pictures of Home, drawn for lelelolo. An admin's own picture always comes first: service pictures on Categories, the Country banner on Promos,
// the other two on Appearance (Pictures and icons).

const SERVICE_ART: Readonly<Record<string, ImageSourcePropType>> = {
  'water-outline': require('../../assets/home/service-plumbing.png'),
  'sparkles-outline': require('../../assets/home/service-cleaning.png'),
  'flash-outline': require('../../assets/home/service-electrician.png'),
  'snow-outline': require('../../assets/home/service-aircon.png'),
  'construct-outline': require('../../assets/home/service-handyman.png'),
  'cube-outline': require('../../assets/home/service-moving.png'),
  'flower-outline': require('../../assets/home/service-massage.png'),
  'school-outline': require('../../assets/home/service-tutor.png'),
  'paw-outline': require('../../assets/home/service-vet.png'),
  'restaurant-outline': require('../../assets/home/service-restaurant.png'),
  'car-outline': require('../../assets/home/service-car.png'),
};
const DENTIST: ImageSourcePropType = require('../../assets/home/service-dentist.png');
const DENTIST_NAME = /dent/i; // the icon for health is shared with doctors and nurses, a tooth is not

/** The coloured picture of a service, by its English name, or null when there is none (then its line icon is drawn). */
export const serviceArt = (englishName: string): ImageSourcePropType | null => (DENTIST_NAME.test(englishName) ? DENTIST : SERVICE_ART[guessCategoryIconName(englishName)] ?? null);

const PHOTO_ART: Readonly<Record<string, ImageSourcePropType>> = {
  'water-outline': require('../../assets/home/photo-plumbing.png'),
  'sparkles-outline': require('../../assets/home/photo-cleaning.png'),
  'flash-outline': require('../../assets/home/photo-electrician.png'),
};
const DENTIST_PHOTO: ImageSourcePropType = require('../../assets/home/photo-dentist.png');
/** The picture on the card of a vendor without a photo, or null when this service has none. */
export const photoArt = (englishName: string): ImageSourcePropType | null => (DENTIST_NAME.test(englishName) ? DENTIST_PHOTO : PHOTO_ART[guessCategoryIconName(englishName)] ?? null);

/** The starting Country banners, by country code, with the colour the picture runs into. */
const BANNER_ART: Readonly<Record<string, { picture: ImageSourcePropType; background: string }>> = {
  TH: { picture: require('../../assets/home/banner-th.png'), background: '#FFCDB4' },
  VN: { picture: require('../../assets/home/banner-vn.png'), background: '#BFE6CF' },
  JP: { picture: require('../../assets/home/banner-jp.png'), background: '#CFCFF0' },
};
export const bannerArt = (countryCode: string | null) => (countryCode ? BANNER_ART[countryCode] ?? null : null);

export const bellArt: ImageSourcePropType = require('../../assets/home/bell.png');
