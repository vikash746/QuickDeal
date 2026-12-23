// A9 task 5 reference SOSL. Run in Developer Console > Execute Anonymous (read-only, no DML).
// Expected: one result, Nova Healthcare (Healthcare).
List<List<SObject>> results = [FIND 'Nova' IN NAME FIELDS RETURNING Account(Name, Industry)];
for (Account a : (List<Account>) results[0]) {
    System.debug(LoggingLevel.INFO, 'A9 SOSL result: ' + a.Name + ' (' + a.Industry + ')');
}
System.debug(LoggingLevel.INFO, 'A9 SOSL result count: ' + results[0].size());
