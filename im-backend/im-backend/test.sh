coverage run --omit '**/migrations/*','**/__init__.py' --source backend,utils,user,friend,conversation,message -m pytest --junit-xml=xunit-reports/xunit-result.xml 
ret=$?
coverage xml -o coverage-reports/coverage.xml
coverage report
exit $ret