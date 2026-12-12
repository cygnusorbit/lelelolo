import type { Metadata } from 'next';
import { LegalPage, type LegalText } from '../../components/LegalPage';

export const metadata: Metadata = { title: 'Privacy policy' };

const en: LegalText = {
  title: 'Privacy policy',
  draftNote: 'DRAFT: this text is a working draft for the beta and has not been reviewed by a lawyer. It is meant to follow the Thai Personal Data Protection Act (PDPA) and must be checked before the public launch.',
  sections: [
    { heading: '1. What we collect', body: [
      'Account: your phone number, name and profile photo if you add them, and your language.',
      'Using the service: orders, chat messages and photos you send, reviews, the places you save, and notifications.',
      'Location: your position is read once when you ask for nearby results, or when a provider shares their live position for a job. We do not track you in the background and we do not keep a history of where you search from. A provider\'s shop position is shown on the map by design.',
      'Provider documents: a provider may upload licences or identity documents so we can verify them. These are private and are seen only by the people who check them.',
    ] },
    { heading: '2. Why we use it', body: [
      'To run the service: show nearby providers, deliver your orders and messages, send notifications you chose, keep people safe, and prevent abuse and fraud.',
      'To improve the service, but only if you switch on anonymous usage counts. These counts contain no names, phone numbers, places or message text, and they are off unless you agree.',
    ] },
    { heading: '3. Who can see it', body: [
      'The provider and the customer on an order can see each other\'s name, the order details and the chat. Other people see only a provider\'s public shop page.',
      'We use service providers to run the platform (for example our database host and a notification service). We do not sell your personal data.',
    ] },
    { heading: '4. Your choices and rights', body: [
      'In Settings you can change notification types, switch anonymous usage counts on or off, block people, download a copy of your data, and ask for your account and data to be deleted.',
      'You may also ask us to correct your data or object to how it is used. Contact details will be added here before the public launch.',
    ] },
    { heading: '5. How long we keep it', body: [
      'We keep your data while your account is open. After you ask for deletion we remove or anonymise it, except what we must keep for legal, tax or safety reasons.',
    ] },
    { heading: '6. Children', body: [
      'The service is not meant for people under 18.',
    ] },
    { heading: '7. Changes', body: [
      'We will tell you about important changes in the app.',
    ] },
  ],
};

const th: LegalText = {
  title: 'นโยบายความเป็นส่วนตัว',
  draftNote: 'ฉบับร่าง: ข้อความนี้เป็นฉบับร่างสำหรับช่วงเบต้า ยังไม่ได้ผ่านการตรวจสอบจากทนายความ จัดทำให้สอดคล้องกับ พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล (PDPA) และต้องตรวจสอบก่อนเปิดตัวต่อสาธารณะ',
  sections: [
    { heading: '1. ข้อมูลที่เราเก็บ', body: [
      'บัญชี: หมายเลขโทรศัพท์ ชื่อและรูปโปรไฟล์หากคุณเพิ่ม และภาษาที่ใช้',
      'การใช้บริการ: ออเดอร์ ข้อความแชทและรูปภาพที่ส่ง รีวิว สถานที่ที่บันทึก และการแจ้งเตือน',
      'ตำแหน่ง: อ่านตำแหน่งของคุณครั้งเดียวเมื่อคุณขอดูผลใกล้เคียง หรือเมื่อผู้ให้บริการแชร์ตำแหน่งสดระหว่างงาน เราไม่ติดตามคุณเบื้องหลัง และไม่เก็บประวัติสถานที่ที่คุณค้นหา ส่วนตำแหน่งร้านของผู้ให้บริการแสดงบนแผนที่ตามการออกแบบ',
      'เอกสารของผู้ให้บริการ: ผู้ให้บริการอาจอัปโหลดใบอนุญาตหรือเอกสารยืนยันตัวตนเพื่อให้เราตรวจสอบ เอกสารเหล่านี้เป็นส่วนตัวและมีเพียงผู้ตรวจสอบเท่านั้นที่เห็น',
    ] },
    { heading: '2. เราใช้ข้อมูลเพื่ออะไร', body: [
      'เพื่อให้บริการทำงาน: แสดงผู้ให้บริการใกล้เคียง ส่งออเดอร์และข้อความ ส่งการแจ้งเตือนที่คุณเลือก ดูแลความปลอดภัย และป้องกันการละเมิดและการฉ้อโกง',
      'เพื่อปรับปรุงบริการ เฉพาะเมื่อคุณเปิดการนับการใช้งานแบบไม่ระบุตัวตน ข้อมูลนี้ไม่มีชื่อ เบอร์โทร สถานที่ หรือข้อความ และปิดไว้จนกว่าคุณจะยินยอม',
    ] },
    { heading: '3. ใครเห็นข้อมูลได้บ้าง', body: [
      'ผู้ให้บริการและลูกค้าในออเดอร์เดียวกันเห็นชื่อ รายละเอียดออเดอร์ และแชทของกันและกัน บุคคลอื่นเห็นเพียงหน้าร้านสาธารณะของผู้ให้บริการ',
      'เราใช้ผู้ให้บริการภายนอกเพื่อเดินระบบ (เช่น ผู้ให้บริการฐานข้อมูลและบริการแจ้งเตือน) เราไม่ขายข้อมูลส่วนบุคคลของคุณ',
    ] },
    { heading: '4. ทางเลือกและสิทธิ์ของคุณ', body: [
      'ในการตั้งค่า คุณเปลี่ยนประเภทการแจ้งเตือน เปิดหรือปิดการนับการใช้งานแบบไม่ระบุตัวตน บล็อกผู้ใช้ ขอสำเนาข้อมูล และขอลบบัญชีและข้อมูลได้',
      'คุณยังขอให้เราแก้ไขข้อมูล หรือคัดค้านการใช้ข้อมูลได้ ช่องทางติดต่อจะเพิ่มที่นี่ก่อนเปิดตัวต่อสาธารณะ',
    ] },
    { heading: '5. เก็บนานแค่ไหน', body: [
      'เราเก็บข้อมูลของคุณตราบที่บัญชียังเปิดอยู่ หลังจากคุณขอลบ เราจะลบหรือทำให้ไม่ระบุตัวตน ยกเว้นข้อมูลที่ต้องเก็บตามกฎหมาย ภาษี หรือเพื่อความปลอดภัย',
    ] },
    { heading: '6. เด็ก', body: [
      'บริการนี้ไม่ได้จัดทำสำหรับผู้ที่อายุต่ำกว่า 18 ปี',
    ] },
    { heading: '7. การเปลี่ยนแปลง', body: [
      'เราจะแจ้งการเปลี่ยนแปลงสำคัญในแอป',
    ] },
  ],
};

export default function Privacy() {
  return <LegalPage en={en} th={th} />;
}
