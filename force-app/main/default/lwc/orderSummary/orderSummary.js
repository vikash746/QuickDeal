import { LightningElement, api, wire } from 'lwc';
import getSummary from '@salesforce/apex/OrderSummaryController.getSummary';

const COLUMNS = [
    { label: 'Product', fieldName: 'productName', type: 'text' },
    { label: 'Qty', fieldName: 'quantity', type: 'number', cellAttributes: { alignment: 'right' } },
    {
        label: 'Unit Price',
        fieldName: 'unitPrice',
        type: 'number',
        typeAttributes: { minimumFractionDigits: 2, maximumFractionDigits: 2 },
        cellAttributes: { alignment: 'right' }
    },
    {
        label: 'Line Total',
        fieldName: 'lineTotal',
        type: 'number',
        typeAttributes: { minimumFractionDigits: 2, maximumFractionDigits: 2 },
        cellAttributes: { alignment: 'right' }
    }
];

export default class OrderSummary extends LightningElement {
    @api recordId;

    columns = COLUMNS;
    summary;
    errorMessage;
    isLoading = true;

    @wire(getSummary, { orderId: '$recordId' })
    wiredSummary({ data, error }) {
        this.isLoading = false;
        if (data) {
            this.summary = data;
            this.errorMessage = undefined;
        } else if (error) {
            this.summary = undefined;
            this.errorMessage = error?.body?.message || 'Unable to load order summary.';
        }
    }

    get hasItems() {
        return Array.isArray(this.summary?.items) && this.summary.items.length > 0;
    }

    get priorityBadgeClass() {
        return this.summary?.priority === 'High Value'
            ? 'slds-theme_warning'
            : 'slds-theme_inverse';
    }
}
