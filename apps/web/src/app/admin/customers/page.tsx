'use client';
import { Shell } from '../../../components/Shell';
import { CustomerList } from '../../../components/CustomerList';

export default function Customers() {
  return <Shell area="master" title="Customers"><CustomerList /></Shell>;
}
