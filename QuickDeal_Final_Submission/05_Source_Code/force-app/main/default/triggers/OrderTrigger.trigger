/**
 * Trigger on Order__c delegating shipping stock logic to OrderTriggerHandler.
 */
trigger OrderTrigger on Order__c (after update) {
    OrderTriggerHandler.handleShipped(Trigger.new, Trigger.oldMap);
}
