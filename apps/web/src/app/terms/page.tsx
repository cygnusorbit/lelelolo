import type { Metadata } from 'next';
import { LegalPage, type LegalText } from '../../components/LegalPage';

export const metadata: Metadata = { title: 'Terms of use' };

const en: LegalText = {
  title: 'Terms of use',
  draftNote: 'DRAFT: this text is a working draft for the beta and has not been reviewed by a lawyer. It is not final legal advice and will change before the public launch.',
  sections: [
    { heading: '1. What the service is', body: [
      'lelelolo is a platform where customers find independent providers near them (for example handymen, cleaners, dentists, lawyers and engineers), chat with them, book or order, and pay.',
      'We are the platform. The service itself is given by the provider, who is responsible for it. We are not the employer, agent or insurer of any provider.',
    ] },
    { heading: '2. Your account', body: [
      'You sign in with your phone number. Keep your phone and sign-in codes private. Tell us if you think someone else is using your account.',
      'You must give true information. Providers must hold any licence or registration that the law needs for the work they offer.',
    ] },
    { heading: '3. Orders, prices and payment', body: [
      'A provider sets their own prices. An order is an agreement between the customer and the provider. Extra charges must be agreed in the app before the work is done.',
      'During the beta, paid plans and platform fees are switched off. We will tell you before that changes.',
    ] },
    { heading: '4. How we expect people to behave', body: [
      'Be respectful. Do not harass, threaten, cheat or pretend to be someone else. Do not use the service for anything illegal or unsafe.',
      'We may remove content, hide a provider, or close an account that breaks these rules. You can report or block a person from the app.',
    ] },
    { heading: '5. Beta', body: [
      'The service is in beta: it may change, stop working for a while or lose features. Founding vendors may be promised a reward; the reward is described in the app and may be changed before it is given.',
    ] },
    { heading: '6. Responsibility', body: [
      'We work to keep the service running, but we cannot promise it will always be available or free of errors. To the extent the law allows, we are not responsible for what providers or customers do, or for losses that come from using the service.',
    ] },
    { heading: '7. Ending your account', body: [
      'You can ask for your account and data to be deleted in Settings. We may close accounts that break these terms.',
    ] },
    { heading: '8. Changes and contact', body: [
      'We will tell you about important changes to these terms in the app. Contact details will be added here before the public launch.',
    ] },
  ],
};

const th: LegalText = {
  title: 'ข้อกำหนดการใช้งาน',
  draftNote: 'ฉบับร่าง: ข้อความนี้เป็นฉบับร่างสำหรับช่วงเบต้า ยังไม่ได้ผ่านการตรวจสอบจากทนายความ ไม่ใช่คำปรึกษาทางกฎหมายฉบับสมบูรณ์ และจะมีการเปลี่ยนแปลงก่อนเปิดตัวต่อสาธารณะ',
  sections: [
    { heading: '1. บริการนี้คืออะไร', body: [
      'lelelolo เป็นแพลตฟอร์มที่ช่วยให้ลูกค้าค้นหาผู้ให้บริการอิสระใกล้ตัว (เช่น ช่างซ่อม แม่บ้านทำความสะอาด ทันตแพทย์ ทนายความ วิศวกร) พูดคุยในแชท จองหรือสั่งงาน และชำระเงิน',
      'เราเป็นเพียงแพลตฟอร์ม งานบริการจริงเป็นความรับผิดชอบของผู้ให้บริการ เราไม่ใช่นายจ้าง ตัวแทน หรือผู้รับประกันของผู้ให้บริการรายใด',
    ] },
    { heading: '2. บัญชีของคุณ', body: [
      'คุณเข้าสู่ระบบด้วยหมายเลขโทรศัพท์ โปรดเก็บโทรศัพท์และรหัสเข้าสู่ระบบเป็นความลับ แจ้งเราหากคิดว่ามีผู้อื่นใช้บัญชีของคุณ',
      'คุณต้องให้ข้อมูลที่เป็นจริง ผู้ให้บริการต้องมีใบอนุญาตหรือการขึ้นทะเบียนตามที่กฎหมายกำหนดสำหรับงานที่เสนอ',
    ] },
    { heading: '3. ออเดอร์ ราคา และการชำระเงิน', body: [
      'ผู้ให้บริการกำหนดราคาเอง ออเดอร์คือข้อตกลงระหว่างลูกค้ากับผู้ให้บริการ ค่าใช้จ่ายเพิ่มเติมต้องตกลงกันในแอปก่อนเริ่มงาน',
      'ในช่วงเบต้า แผนแบบเสียเงินและค่าธรรมเนียมแพลตฟอร์มยังปิดอยู่ เราจะแจ้งให้ทราบก่อนมีการเปลี่ยนแปลง',
    ] },
    { heading: '4. สิ่งที่เราคาดหวังจากผู้ใช้', body: [
      'โปรดให้เกียรติผู้อื่น ห้ามคุกคาม ข่มขู่ โกง หรือแอบอ้างเป็นผู้อื่น ห้ามใช้บริการเพื่อสิ่งที่ผิดกฎหมายหรือไม่ปลอดภัย',
      'เราอาจลบเนื้อหา ซ่อนผู้ให้บริการ หรือปิดบัญชีที่ฝ่าฝืนกฎเหล่านี้ คุณรายงานหรือบล็อกผู้ใช้อื่นได้จากในแอป',
    ] },
    { heading: '5. ช่วงเบต้า', body: [
      'บริการอยู่ในช่วงทดลอง (เบต้า) อาจมีการเปลี่ยนแปลง หยุดทำงานชั่วคราว หรือเปลี่ยนฟีเจอร์ ผู้ให้บริการผู้ร่วมก่อตั้งอาจได้รับสัญญาว่าจะมีรางวัล รายละเอียดแสดงในแอปและอาจเปลี่ยนแปลงก่อนมอบรางวัล',
    ] },
    { heading: '6. ความรับผิดชอบ', body: [
      'เราพยายามให้บริการทำงานได้ต่อเนื่อง แต่ไม่สามารถรับรองว่าจะใช้งานได้ตลอดเวลาหรือไม่มีข้อผิดพลาด ภายใต้ขอบเขตที่กฎหมายอนุญาต เราไม่รับผิดชอบต่อการกระทำของผู้ให้บริการหรือลูกค้า หรือความเสียหายที่เกิดจากการใช้บริการ',
    ] },
    { heading: '7. การยุติบัญชี', body: [
      'คุณขอลบบัญชีและข้อมูลได้ในการตั้งค่า เราอาจปิดบัญชีที่ฝ่าฝืนข้อกำหนดนี้',
    ] },
    { heading: '8. การเปลี่ยนแปลงและช่องทางติดต่อ', body: [
      'เราจะแจ้งการเปลี่ยนแปลงสำคัญของข้อกำหนดนี้ในแอป ช่องทางติดต่อจะเพิ่มที่นี่ก่อนเปิดตัวต่อสาธารณะ',
    ] },
  ],
};

export default function Terms() {
  return <LegalPage en={en} th={th} />;
}
