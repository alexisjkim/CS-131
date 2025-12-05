from intbase import InterpreterBase, ErrorType
from brewparse import parse_program
import copy

NIL = object() # default value for Objects
VOID = object() # return type of void functions
DEFAULT = object() # what run_statement() runs for an empty return statement return; so run_function() knows to return default value

class Object:
    def __init__(self):
        self.dict = {}
    
    def __repr__(self):
        if (self.dict == NIL):
            return "NIL"
        else:
            return str(self.dict)
        

class Interface:
    def __init__(self):
        self.fields = []


    def __repr__(self):
        if (self.dict == NIL):
            return "NIL"
        else:
            return str(self.dict)


class Function:
    def __init__(self, node):
        self.node = node
        self.variable_map = [] # used for lambdas, where you keep track of the scope at the time

    def __repr__(self):
        return self.node.dict["name"]




class Interpreter(InterpreterBase):

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp)

    def run(self, program):

        # generate Abstract Syntax Tree based on program. second argument True to produce a diagram of the AST
        # starts on root node, which is program node
        self.ast = parse_program(program, False)

        # python stack for scoping. will be a list of dictionaries, where key = variable name and value = variable value.
        # this one holds global variables such as function names
        self.variable_map = []
        self.variable_map.append({})

        # check that all functions have valid parameter types
        self.check_functions_validity(self.ast)

        # check some stuff about the interfaces
        self.check_interfaces_validity(self.ast)

        # add all functions to the first variable map level
        self.add_functions_to_scope(self.ast)

        # get main function
        main_node = self.get_main_from_program(self.ast)

        # run main function
        self.call_function(main_node, self.variable_map)

     # given a program node, go through its list of functions to get the main function
    def get_main_from_program(self, program_node):

        for node in program_node.dict["functions"]:
            if node.get("name") == "main":
                return node
            
        # if you made it here, there is no main() function
        super().error(ErrorType.NAME_ERROR, "No main() function was found")

    # called once at the start of running; makes sure that:
    # no two functions have the same name + type signature (note: all interfaces are treated as 'o' type for parameters)
    # every function's name ends with a valid type letter
    # every function parameter ends with a type character ('i', 's', 'b', 'o') 
    def check_functions_validity(self, program_node):

        for node in program_node.dict["functions"]:

            function_name = node.dict["name"]
            function_type = function_name[-1]

            if (function_name != "main" and function_type != 'i' and function_type != 's' and function_type != 'b' and function_type != 'o' and function_type != 'v' and function_type != 'f' and not function_type.isupper()):
                super().error(ErrorType.TYPE_ERROR, "Function name does not have a valid type")

            for arg in node.dict["args"]:
                last_letter = arg.dict["name"][-1]

                if last_letter != 'i' and last_letter != 's' and last_letter != 'b' and last_letter != 'o' and last_letter != 'f' and not last_letter.isupper():
                    super().error(ErrorType.TYPE_ERROR, "Function parameter does not have a valid type")

            
        # checking if two functions have the same name + type signature
        for i in range(0, len(program_node.dict["functions"])):
            node1 = program_node.dict["functions"][i]

            for j in range(i+1, len(program_node.dict["functions"])):
                node2 = program_node.dict["functions"][j]

                # if two functions have the same name and number of args:
                if node1.dict["name"] == node2.dict["name"] and len(node1.dict["args"]) == len(node2.dict["args"]):
                    
                    same_signatures = True

                    # check if all their args are the same type
                    for k in range(0, len(node1.dict["args"])):
                        type1 = node1.dict["args"][k].dict["name"][-1]
                        type2 = node2.dict["args"][k].dict["name"][-1]

                        # if either of the parameters are interface type, convert them to Object type for comparison
                        if type1.isupper():
                            type1 = 'o'
                        if type2.isupper():
                            type2 = 'o'

                        if type1 != type2:
                            same_signatures = False

                    if same_signatures:
                        super().error(ErrorType.NAME_ERROR, "Two functions have the same name and signature")


    # called once at the start of running
    # checks that interfaces all have valid names (i.e. a single uppercase letter)
    # checks that no interface name is used twice
    # checks that no interface has two fields with the same name                    
    def check_interfaces_validity(self, program_node):

        # if no interfaces, then just return
        if "interfaces" not in program_node.dict:
            return

        for i in range(0, len(program_node.dict["interfaces"])):

            node1 = program_node.dict["interfaces"][i]
            node1_name = node1.dict["name"]

            # check that node1 has a valid name (single uppercase letter)
            if len(node1_name) != 1 or not node1_name[0].isupper():
                super().error(ErrorType.NAME_ERROR, "interface does not have a valid name")


            # check that all of node1's fields are valid types
            for j in range(0, len(node1.dict["fields"])):
                field1 = node1.dict["fields"][j]
                last_letter = field1.dict["name"][-1]
                if last_letter != 'i' and last_letter != 's' and last_letter != 'b' and last_letter != 'f' and last_letter != 'o' and not last_letter.isupper(): 
                    super().error(ErrorType.TYPE_ERROR, "interface field does not have a valid type")

            # check that node1 doesn't have two fields with the same name
            for j in range(0, len(node1.dict["fields"])):
                field1 = node1.dict["fields"][j]
                for k in range(j+1, len(node1.dict["fields"])):
                    field2 = node1.dict["fields"][k]

                    if field1.dict["name"] == field2.dict["name"]:
                        super().error(ErrorType.NAME_ERROR, "interface has two fields with the same name")


            for j in range(i+1, len(program_node.dict["interfaces"])):
                node2 = program_node.dict["interfaces"][j]
                node2_name = node2.dict["name"]

                # check that no interface name is used twice
                if node1_name == node2_name:
                    super().error(ErrorType.NAME_ERROR, "cannot have two interfaces with the same name")


    # when an interface is used, check its validity
    # checks that the interface has a valid name (i.e. a single uppercase letter)
    # checks that the name is not used twice
    # checks that it doesn't have two fields with the same name  
    def check_interface_validity(self, interface_name):
        if "interfaces" not in self.ast.dict:
            super().error(ErrorType.NAME_ERROR, "Interface not found")

        if len(interface_name) != 1 or not interface_name[-1].isupper():
            super().error(ErrorType.NAME_ERROR, "Interface has invalid name")

        count = 0
        for i in range(0, len(self.ast.dict["interfaces"])):
            if self.ast.dict["interfaces"][i].dict["name"] == interface_name:
                count += 1

        if count == 0:
            super().error(ErrorType.NAME_ERROR, "Interface not found")
        if count > 1:
            super().error(ErrorType.NAME_ERROR, "Interface duplicated")


    # add all functions to the first level of the variable map; key = function name, value = new Function instance where node = the function node                       
    def add_functions_to_scope(self, program_node):
        for function_node in program_node.dict["functions"]:
            new_function = Function(function_node)
            self.variable_map[0][function_node.dict["name"]] = new_function

    # given the name of a function, go through our list of functions and return its node
    def get_function_node(self, function_name, arg_values):

        node_answer = None

        for node in self.ast.get("functions"):

            # if the name of this function matches, and the argument count is the same:
            if node.get("name") == function_name and len(node.dict["args"]) == len(arg_values):

                parameter_match = True

                # check that the type of each parameter matches the passed-in argument
                for i, arg_value in enumerate(arg_values):

                    last_letter = node.dict["args"][i].dict["name"][-1]

                    if last_letter == 'i' and (not isinstance(arg_value, int) or isinstance(arg_value, bool)):
                        parameter_match = False
                    elif last_letter == 's' and not isinstance(arg_value, str):
                        parameter_match = False
                    elif last_letter == 'b' and not isinstance(arg_value, bool):
                        parameter_match = False
                    elif (last_letter == 'o' or last_letter.isupper()) and not isinstance(arg_value, Object):
                        parameter_match = False
                    elif last_letter == 'f' and not isinstance(arg_value, Function):
                        parameter_match = False

                # all parameters match, so return this node
                if parameter_match:

                    # if we already found a function match and we found another, then this is an error
                    if node_answer != None:
                        super().error(ErrorType.NAME_ERROR, "Duplicate function signatures found")
                    node_answer = node
                    return node_answer
                
        # if you didn't find a node, then the function doesn't exist, so it's an error
        if node_answer == None:
            super().error(ErrorType.NAME_ERROR, "Function with this name was not found")

        return node_answer
            

    # run a statement by checking if it's a variable definition, assignment, or function call, and calling its respective function
    def run_statement(self, statement_node, variable_map):

        elem_type = statement_node.elem_type

        # vardef case
        if elem_type == "vardef":
            self.run_statement_vardef(statement_node, variable_map)
            return None

        # bvardef case
        elif elem_type == "bvardef":
            self.run_statement_bvardef(statement_node, variable_map)
            return None

        # assignment case
        elif elem_type == "=":
            self.run_statement_assignment(statement_node, variable_map)
            return None

        # function call case
        elif elem_type == "fcall":
            self.run_statement_fcall(statement_node, variable_map)
            return None

        # if statement case
        elif elem_type == "if":
            variable_map.append({}) # local scope for if statement
            return_value = self.run_statement_if(statement_node, variable_map)
            variable_map.pop() # remove that local scope
            return return_value

        # while statement case
        elif elem_type == "while":
            
            return_value = self.run_statement_while(statement_node, variable_map)

            return return_value

        # return statement case
        elif elem_type == "return":
            return self.run_statement_return(statement_node, variable_map)


    # if it's a variable definition statement, add it to the variable map
    def run_statement_vardef(self, statement_node, variable_map):

        var_name = statement_node.get("name")

        # if variable name doesn't end with one of the valid types, then error
        last_letter = var_name[-1]
        if (last_letter != 'i' and last_letter != 's' and last_letter != 'b' and last_letter != 'o' and last_letter != 'f' and not last_letter.isupper()):
            super().error(ErrorType.TYPE_ERROR, "Variable name does not end with a valid type character")


        # if the variable name already exists, return error
        for i in range(0, len(variable_map) - 1): # skip the last scope because that's for bvardef
            if var_name in variable_map[i]:
                super().error(ErrorType.NAME_ERROR, "Variable defined more than once")

        if len(variable_map) == 1 and var_name in variable_map[0]:
            super().error(ErrorType.NAME_ERROR, "Variable defined more than once")

        # add new variable to the variable map at function scope, with the default initial value
        if last_letter == 'i':
            variable_map[0][var_name] = 0
        elif last_letter == 's':
            variable_map[0][var_name] = ""
        elif last_letter == 'b':
            variable_map[0][var_name] = False
        elif last_letter == 'o':
            variable_map[0][var_name] = NIL
        elif last_letter == 'f' or last_letter.isupper():
            variable_map[0][var_name] = NIL
        else:
            super().error(ErrorType.TYPE_ERROR, "Variable name does not have valid type")


    # run a bvardef statement
    def run_statement_bvardef(self, statement_node, variable_map):
        var_name = statement_node.get("name")

        # if variable name doesn't end with one of the valid types, then error
        last_letter = var_name[-1]
        if (last_letter != 'i' and last_letter != 's' and last_letter != 'b' and last_letter != 'o' and last_letter != 'f' and not last_letter.isupper()):
            super().error(ErrorType.TYPE_ERROR, "Variable name does not end with a valid type character")

        # if the variable name already exists, return error
        # for i in range(1, len(variable_map)): # skip first scope because that's for vardef
        if var_name in variable_map[-1]:
            super().error(ErrorType.NAME_ERROR, "Variable defined more than once")

        # add new variable to the variable map at the MOST LOCAL SCOPE, with initial value of None
        if last_letter == 'i':
            variable_map[-1][var_name] = 0
        elif last_letter == 's':
            variable_map[-1][var_name] = ""
        elif last_letter == 'b':
            variable_map[-1][var_name] = False
        elif last_letter == 'o':
            variable_map[-1][var_name] = NIL
        elif last_letter == 'f' or last_letter.isupper():
            variable_map[-1][var_name] = NIL


    # if it's an assignment statement, update variable map with new value
    def run_statement_assignment(self, statement_node, variable_map):

        # compute new value
        new_value = self.evaluate_expression(statement_node.dict["expression"], variable_map)

        if new_value is VOID:
            super().error(ErrorType.TYPE_ERROR, "Cannot assign void value to a variable")

        # split the variable name by . to check if it's a nested object assignment
        split_name = statement_node.dict["var"].split(".")
        var_name = split_name[-1]

        # find out whether it's a nested assignment or not
        nested = False
        if len(split_name) > 1:
            nested = True

        last_letter = var_name[-1]
        if last_letter == 'i' and (not isinstance(new_value, int) or isinstance(new_value, bool)):
            super().error(ErrorType.TYPE_ERROR, "Not allowed to assign non-int value to int variable")
        elif last_letter == 's' and not isinstance(new_value, str):
            super().error(ErrorType.TYPE_ERROR, "Not allowed to assign non-str value to str variable")
        elif last_letter == 'b' and not isinstance(new_value, bool):
            super().error(ErrorType.TYPE_ERROR, "Not allowed to assign non-bool value to bool variable")
        elif last_letter == 'o' and not isinstance(new_value, Object) and new_value is not NIL:
            super().error(ErrorType.TYPE_ERROR, "Not allowed to assign non-Object value to Object variable")
        elif last_letter == 'f' and not isinstance(new_value, Function) and new_value is not NIL:
            super().error(ErrorType.TYPE_ERROR, "Not allowed to assign non-function value to function variable")
        elif last_letter.isupper() and not self.is_interface_instance(last_letter, new_value):
            super().error(ErrorType.TYPE_ERROR, f"Not allowed to assign a value that is not of interface {last_letter}")


        if last_letter == 'o':

            if len(split_name) == 1:
                for scope in reversed(variable_map):
                    if var_name in scope:

                        if new_value == NIL:
                            scope[var_name] = NIL
                        if scope[var_name] == NIL:
                            scope[var_name] = new_value
                        else:
                            scope[var_name] = new_value

                        return
                super().error(ErrorType.NAME_ERROR, "Object name not found")
                

            current_object = self.get_object(split_name[0:-1], variable_map)

            if (current_object == NIL):
                super().error(ErrorType.FAULT_ERROR, "Faulty access through uninitialized object")

            if (new_value == NIL):
                current_object.dict[var_name] = NIL
                return
            
            current_object.dict[var_name] = new_value
            return

        # non-object types
        else:

            if nested:
                current_object = self.get_object(split_name[0:-1], variable_map) # path but without the last one
                if current_object == NIL:
                    super().error(ErrorType.FAULT_ERROR, "Faulty object access")

                current_object.dict[var_name] = new_value
                return
            
            else:
                self.set_variable(var_name, new_value, variable_map)
                return




    # if it's a function call, call that function and return its value
    def run_statement_fcall(self, statement_node, variable_map):
        return self.call_function(statement_node, variable_map)
    

    def run_statement_if(self, statement_node, variable_map):

        condition_answer = self.evaluate_expression(statement_node.get("condition"), variable_map)

        if type(condition_answer) != bool:
            super().error(ErrorType.TYPE_ERROR, "condition for if statement is not a bool")
        if condition_answer:
            for statement in statement_node.dict["statements"]:
                return_value = self.run_statement(statement, variable_map)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

        else:
            if statement_node.dict["else_statements"] is None:
                return None

            for statement in statement_node.dict["else_statements"]:
                return_value = self.run_statement(statement, variable_map)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

        return None



    def run_statement_while(self, statement_node, variable_map):

        condition_answer = self.evaluate_expression(statement_node.dict["condition"], variable_map)
        if type(condition_answer) != bool:
            super().error(ErrorType.TYPE_ERROR, "condition for while statement is not a bool")

        while condition_answer:

            variable_map.append({}) # create a local scope

            for statement in statement_node.dict["statements"]:
                return_value = self.run_statement(statement, variable_map)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

            condition_answer = self.evaluate_expression(statement_node.dict["condition"], variable_map)

            variable_map.pop() # remove that local scope

        return None


    def run_statement_return(self, statement_node, variable_map):

        if statement_node.get("expression") is None:
            return DEFAULT # this tells run_function() that there was a return value, so return the default

        return_value = self.evaluate_expression(statement_node.dict["expression"], variable_map)
        if (return_value is None):
            return DEFAULT
        return return_value




    # returns the value of the evaluated expression
    def evaluate_expression(self, expression_node, variable_map):
        
        elem_type = expression_node.elem_type

        if elem_type == "func":
            new_lambda = Function(expression_node)

            for scope in variable_map:
                new_lambda.variable_map.append(copy.copy(scope))

            return new_lambda

        if elem_type == "fcall":
            return self.call_function(expression_node, variable_map)
        
        elif elem_type == "convert":
            return self.evaluate_expression_convert(expression_node, variable_map)

        elif elem_type == "qname":
            var_name = expression_node.dict["name"]
            return self.evaluate_expression_qname(var_name, variable_map)
        
        elif elem_type == "string":
            return expression_node.dict["val"]
        
        elif elem_type == "int":
            return expression_node.dict["val"]

        elif elem_type == "bool":
            return expression_node.dict["val"]
        
        elif elem_type == "@":
            o = Object()
            return o
    
        elif elem_type == "nil":
            return NIL
        
        elif elem_type == "neg":
            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            if (type(op1) != int):
                super().error(ErrorType.TYPE_ERROR, "negation operand is not an int")

            return -1 * op1
        
        elif elem_type == "!":
            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            if (type(op1) != bool):
                super().error(ErrorType.TYPE_ERROR, "negation operand is not an int")

            return not op1
    
        else:

            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            op2 = self.evaluate_expression(expression_node.dict["op2"], variable_map)

            return self.evaluate_expression_binaryoperator(elem_type, op1, op2)
    
    
    # return the result of the integer addition or subtraction
    def evaluate_expression_binaryoperator(self, elem_type, op1, op2):

        if elem_type == "+":
            # isinstance(x, int) will return true if x is a bool. so, also need to check that it's not a bool.
            if isinstance(op1, int) and isinstance(op2, int) and not isinstance(op1, bool) and not isinstance(op2, bool):
                return op1 + op2
            
            elif isinstance(op1, str) and isinstance(op2, str):
                return op1 + op2
            
            else:
                super().error(ErrorType.TYPE_ERROR, "+ operand are not both int or both string") 
    
        elif elem_type == "-":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "- operand is not an int") 

            return op1 - op2
        
        elif elem_type == "*":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "* operand is not an int") 

            return op1 * op2
        
        elif elem_type == "/":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "/ operand is not an int") 

            return op1 // op2
        
        elif elem_type == "<":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "< operand is not an int") 

            return op1 < op2
        
        elif elem_type == "<=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "<= operand is not an int") 

            return op1 <= op2
        
        elif elem_type == ">":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "> operand is not an int") 

            return op1 > op2
        
        elif elem_type == ">=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, ">= operand is not an int") 

            return op1 >= op2
        
        elif elem_type == "==":

            if (op1 is NIL and op2 is NIL):
                return True
            if (op1 is NIL or op2 is NIL):
                return False

            if type(op1) != type(op2):
                return False

            return op1 == op2
        
        elif elem_type == "!=":

            if (op1 is NIL and op2 is NIL):
                return False
            if (op1 is NIL or op2 is NIL):
                return True

            if type(op1) != type(op2):
                return True

            return op1 != op2
        
        elif elem_type == "&&":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "&& operands are not bool") 

            return op1 and op2
        
        elif elem_type == "||":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "|| operands are not bool") 

            return op1 or op2
        

    def evaluate_expression_convert(self, expression_node, variable_map):
        to_type = expression_node.dict["to_type"]

        if to_type == "int":
            return self.custom_function_int(expression_node, variable_map)
        
        elif to_type == "str":
            return self.custom_function_str(expression_node, variable_map)
        
        elif to_type == "bool":
            return self.custom_function_bool(expression_node, variable_map)
            


    # return the value of this variable
    def evaluate_expression_qname(self, var_name, variable_map):
        
        # split the variable name by . to check if it's a nested object assignment
        split_name = var_name.split(".")
        
        # not a nested variable
        if len(split_name) == 1:
            for scope in reversed(variable_map):
                if var_name in scope:
                    return scope[var_name]
            
            super().error(ErrorType.NAME_ERROR, "Variable does not exist") 

        # nested variable
        else:
            
            current_object = self.get_object(split_name[0:-1], variable_map)

            if (current_object == NIL) or (current_object.dict == NIL):
                super().error(ErrorType.FAULT_ERROR, "Faulty reference of nil object")

            if split_name[-1] not in current_object.dict:
                super().error(ErrorType.NAME_ERROR, "Object path doesn't exist")

            return current_object.dict[split_name[-1]]
        


    def run_function(self, function_node, variable_map):

        return_value = None

        for statement_node in function_node.get("statements"):
            return_value = self.run_statement(statement_node, variable_map)
            if return_value is not None:
                break

        if return_value is None:
            return_value = DEFAULT

        function_name = function_node.dict["name"]
        last_letter = function_name[-1]

         # if there was no return value, then set the return value to the default for that type
        if return_value is DEFAULT:
            if last_letter == 'i':
                return_value = 0
            elif last_letter == 's':
                return_value = ""
            elif last_letter == 'b':
                return_value = False
            elif last_letter == 'o':
                return_value = NIL
            elif last_letter == 'v' or function_name == "main":
                return_value = VOID
            elif last_letter == 'f' or last_letter.isupper():
                return_value = NIL

        # if there was a return value, then make sure that it matches with the function's type
        elif return_value != DEFAULT:
            if last_letter == 'i' and (not isinstance(return_value, int) or isinstance(return_value, bool)):
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not an int")
            elif last_letter == 's' and not isinstance(return_value, str):
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not a str")
            elif last_letter == 'b' and not isinstance(return_value, bool):
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not a bool")
            elif (last_letter == 'o' or last_letter.isupper()) and not isinstance(return_value, Object) and return_value is not NIL:
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not an object")
            elif last_letter == 'f' and not isinstance(return_value, Function):
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not a function")
            elif last_letter == 'v' and return_value != VOID:
                super().error(ErrorType.TYPE_ERROR, "Return type of function is not a void")
            elif function_name == "main":
                super().error(ErrorType.TYPE_ERROR, "Main function should not have a return value")
       

        
            
        return return_value


    # given a function node, call a function, and return its value. if the function has no return type, then return None.
    def call_function(self, expression_node, variable_map):

        function_name = expression_node.dict["name"]

        if function_name == "print":
            return self.custom_function_print(expression_node, variable_map)

        elif function_name == "inputi":
            return self.custom_function_inputi(expression_node, variable_map)
        
        elif function_name == "inputs":
            return self.custom_function_inputs(expression_node, variable_map)
        

        '''

        if you made it here, then you are calling a user-defined function (not a built-in one)

        how function parameters are handled:
        in call_function(), the caller will create a new variable_map called new_variable_map; this is the nested scopes for the callee to use.
        then, the caller will load new_variable_map[0] (i.e. function-level scope) with all the parameters and their initial values.
        in reference_args, caller will keep track of the mapping of <name of the reference variable in caller function> to <name of the reference variable in callee function>
        then call run_function() to run the function, and make changes to new_variable_map
        after run_function(), updated values for the parameters will be reflected in new_variable_map. using reference_args, update the caller's variable_map with these values.
        
        '''

        selfo = None
        function_node = None

        # first, check if it's a function that's inside an object, and if so, change function name to the appropriate function
        split_name = function_name.split(".")
        if len(split_name) != 1:
            
            current_object = self.get_object(split_name[0:-1], variable_map)

            if (current_object == NIL) or (current_object.dict == NIL):
                super().error(ErrorType.FAULT_ERROR, "Faulty reference of nil object")

            if split_name[-1] not in current_object.dict:
                super().error(ErrorType.NAME_ERROR, "Object path doesn't exist")

            selfo = current_object

            function_node = current_object.dict[split_name[-1]]

        else:
            for scope in reversed(variable_map):
                if function_name in scope:
                    function_node = scope[function_name]
                    
        if function_node == NIL:
            super().error(ErrorType.FAULT_ERROR, "Cannot call a function with value NIL")
        if function_node == None:
            super().error(ErrorType.NAME_ERROR, "Function does not exist")

        if len(function_node.node.dict["args"]) != len(expression_node.dict["args"]):
            super().error(ErrorType.TYPE_ERROR, "Function arguments do not match parameters")
            
        function_name = function_node.node.dict["name"]

        new_variable_map = []

        # if it's a lambda, then the lambda's scope comes from the function variable map we stored at the time of lambda's creation
        if function_name == "lambdav" or function_name == "lambdai" or function_name == "lambdas" or function_name == "lambdab" or function_name == "lambdaf" or function_name == "lambdao":
            new_variable_map = function_node.variable_map
        
        # if it's not a lambda, then the scope is just the globals
        else:
            for scope in self.variable_map:
                new_variable_map.append(copy.copy(scope))
            # new_variable_map.append({})

        if selfo != None:
            new_variable_map[0]["selfo"] = selfo

        arg_values = []
        for arg in expression_node.dict["args"]:
            arg_value = self.evaluate_expression(arg, variable_map)
            if (arg_value is VOID):
                super().error(ErrorType.TYPE_ERROR, "Can't use void as a parameter")
            arg_values.append(arg_value)


        reference_args = {}

        
    

        # put the arguments into the function level scope; key is the formal parameter name, value is the passed in value
        for i, arg in enumerate(function_node.node.dict["args"]):
            arg_name = arg.dict["name"]
            arg_value = arg_values[i]

            # if the parameter is an interface, check that the passed-in value really is an object with that interface
            if arg_name[-1].isupper() and not self.is_interface_instance(arg_name[-1], arg_value):
                super().error(ErrorType.TYPE_ERROR, "Function parameter value is not an instance of the interface")


            new_variable_map[0][arg_name] = arg_value

            # if it's pass by reference, then reference_args [ name of the variable here ] = name of the variable inside the function
            if arg.dict["ref"] == True:
                reference_args[expression_node.dict["args"][i].dict["name"]] = arg_name


        # call the function with our new variable map
        return_value = self.run_function(function_node.node, new_variable_map)

        # load any pass by reference parameters back into their variables
        for key, value in reference_args.items():
            new_value = self.get_variable(value, new_variable_map)
            
            split_name = key.split(".")

            
            if len(split_name) == 1:
                set_variable_result = self.set_variable(key, new_value, variable_map)
                if set_variable_result != True:
                    super().error(ErrorType.NAME_ERROR, "Can't find a variable with this name")

            else:
                current_object = self.get_object(split_name[0:-1], variable_map)
                current_object.dict[split_name[-1]] = new_value

        return return_value
    


    def call_lambda(self, expression_node, variable_map):

        function_name = expression_node.dict["name"]

        # first, check if it's a function that's inside an object, and if so, change function name to the appropriate function
        split_name = function_name.split(".")
        selfo = None

        function_node = None

        if len(split_name) != 1:
            
            current_object = self.get_object(split_name[0:-1], variable_map)

            if (current_object == NIL) or (current_object.dict == NIL):
                super().error(ErrorType.FAULT_ERROR, "Faulty reference of nil object")

            if split_name[-1] not in current_object.dict:
                super().error(ErrorType.NAME_ERROR, "Object path doesn't exist")

            selfo = current_object

            function_node = current_object.dict[split_name[-1]]

        else:

            # get the function node from the variable map
            function_node = self.get_variable(function_name, variable_map)
        

        # get lambda scope from the lambda's closure
        new_variable_map = function_node.variable_map

        # print("function node variable map: ", function_node.variable_map)

        if selfo != None:
            new_variable_map[0]["selfo"] = selfo


        arg_values = []
        for arg in expression_node.dict["args"]:
            arg_value = self.evaluate_expression(arg, variable_map)
            if (arg_value is VOID):
                super().error(ErrorType.TYPE_ERROR, "Can't use void as a parameter")
            arg_values.append(arg_value)

        reference_args = {}    

        # put the arguments into the function level scope; key is the formal parameter name, value is the passed in value
        for i, arg in enumerate(function_node.node.dict["args"]):
            arg_name = arg.dict["name"]
            arg_value = arg_values[i]

            new_variable_map[0][arg_name] = arg_value

            # if it's pass by reference, then reference_args [ name of the variable here ] = name of the variable inside the function
            if arg.dict["ref"] == True:
                reference_args[expression_node.dict["args"][i].dict["name"]] = arg_name

        # call the function with our new variable map
        return_value = self.run_function(function_node.node, new_variable_map)

        # load any pass by reference parameters back into their variables
        for key, value in reference_args.items():
            new_value = self.get_variable(value, new_variable_map)
            
            split_name = key.split(".")

            
            if len(split_name) == 1:
                set_variable_result = self.set_variable(key, new_value, variable_map)
                if set_variable_result != True:
                    super().error(ErrorType.NAME_ERROR, "Can't find a variable with this name")

            else:
                current_object = self.get_object(split_name[0:-1], variable_map)
                current_object.dict[split_name[-1]] = new_value

        return return_value
        

        
    
    # given a list of nested scopes, finds the most local value of the variable
    # returns the variable's value if the variable has been declared; returns None if the variable has not been declared
    def get_variable(self, var_name, variable_map):
        for scope in reversed(variable_map):
            if var_name in scope:
                return scope[var_name]
            
        return None
    

    # given a list of nested scopes, sets a variable's value to the given value
    # returns True if the variable is successfully found and set; returns None if the variable name isn't in any scope
    def set_variable(self, var_name, value, variable_map):

        for scope in reversed(variable_map):
            if var_name in scope:

                last_letter = var_name[-1]

                if last_letter == 'i' and (not isinstance(value, int) or isinstance(value, bool)):
                    super().error(ErrorType.TYPE_ERROR, "Can't assign non-int value to an int variable")
                elif last_letter == 's' and not isinstance(value, str):
                    super().error(ErrorType.TYPE_ERROR, "Can't assign non-str value to a str variable")
                elif last_letter == 'b' and not isinstance(value, bool):
                    super().error(ErrorType.TYPE_ERROR, "Can't assign non-bool value to a bool variable")
                elif last_letter == 'o' and not isinstance(value, Object):
                    super().error(ErrorType.TYPE_ERROR, "Can't assign non-object value to an object variable")

                scope[var_name] = value
                return True
            
        return None
    

    # given a nested object path (given as a list) and a variable map, return the last object
    # every element in var_name must be an object name
    # ex. var_name = ["io", "nested1o", "nested2o"]. then the Object for nested2o in the variable_map will be returned.
    def get_object(self, split_name, variable_map):

        current_object = self.get_variable(split_name[0], variable_map)

        if current_object is None:
            super().error(ErrorType.NAME_ERROR, "Object variable doesn't exist")


        # go through each nested scope. at the end of this for loop, current_object = the final object in the assignment
        for i in range(1, len(split_name)):

            # if the current level is NIL or not an object, but it should be an object because we still have more nesting to go, then error
            if current_object == NIL:
                super().error(ErrorType.FAULT_ERROR, "Faulty access through uninitialized object")

            if not isinstance(current_object, Object):
                super().error(ErrorType.TYPE_ERROR, "Variable is not of type object")


            # if the current level is an object, but it doesn't contain split_name[i] as a key when it should, then error
            if split_name[i] not in current_object.dict:
                super().error(ErrorType.NAME_ERROR, "Object path doesn't exist")

            current_object = current_object.dict[split_name[i]]

            if not isinstance(current_object, Object) and current_object is not NIL:
                super().error(ErrorType.TYPE_ERROR, "Can't access a member on a non-object base")


        if current_object == NIL:
                super().error(ErrorType.FAULT_ERROR, "Faulty access through uninitialized object")

        if not isinstance(current_object, Object):
            super().error(ErrorType.TYPE_ERROR, "Variable is not of type object")

        return current_object
    
    def get_interface_node(self, interface_name):

        # if there are no interfaces in the program node, then this interface also doesn't exist
        if "interfaces" not in self.ast.dict:
            super().error(ErrorType.NAME_ERROR, f"Interface with name{interface_name} not declared")  

        for node in self.ast.dict["interfaces"]:
            if node.dict["name"] == interface_name:
                return node

        # couldn't find an interface with that name, so error
        super().error(ErrorType.NAME_ERROR, f"Interface with name{interface_name} not declared")  
        

    def is_interface_instance(self, interface_name, value):

        self.check_interface_validity(interface_name)

        if value == NIL:
            return True
        
        # get the interface node
        node = self.get_interface_node(interface_name)

        # check that the value has all of the fields required by the interface
        for field_node in node.dict["fields"]:

            field_name = field_node.dict["name"]

            # make sure a field with the same name exists in value
            if field_name not in value.dict:
                return False

            # if it's a function, make sure the function's parameter count, types, pass by reference or not, are all the same
            last_letter = field_name[-1]

            # if there is an instance of an interface in another interface, recursively make sure that value holds 
            # if last_letter.isupper():
            #     if value.dict[field_name] is not NIL and not self.is_interface_instance(field_name, value.dict[field_name]):
            #         return False

            if (last_letter == 'o' or last_letter == 'f' or last_letter.isupper()) and value.dict[field_name] == NIL:
                continue
            
            # if it's a function, make sure the parameters match
            if last_letter == 'f':
                
                value_function_node = value.dict[field_name].node

                # make sure parameter count is the same
                if len(field_node.dict["params"]) != len(value_function_node.dict["args"]):
                    return False
                
                # make sure each parameter type is the same
                for i in range(0, len(field_node.dict["params"])):
                    name1 = field_node.dict["params"][i].dict["name"]
                    ref1 = field_node.dict["params"][i].dict["ref"]

                    name2 = value_function_node.dict["args"][i].dict["name"]
                    ref2 = value_function_node.dict["args"][i].dict["ref"]


                    if (name1[-1] != name2[-1]):
                        
                        # if the given value's function parameter is stricter, then it's ok
                        if name1[-1] == 'o' and name2[-1].isupper():
                            continue
                        return False
                    
                    if (ref1 != ref2):
                        return False
            
        return True


    def custom_function_print(self, print_node, variable_map):

        print_string = ""

        for i in print_node.dict["args"]:

            string_part = self.evaluate_expression(i, variable_map)

            if (string_part is NIL):
                print_string += "None"

            elif (string_part is VOID):
                super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

            # if it's a bool (stored as True or False in python), we want to print it out in lowercase as true or false
            elif (isinstance(string_part, bool)): 
                print_string += str(string_part).lower()


            # otherwise, just print out the normal string version
            else:
                print_string += str(string_part)
        
        super().output(print_string)

        return VOID

    
    def custom_function_inputi(self, inputi_node, variable_map):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputi_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputi_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputi_node.dict["args"][0], variable_map))
        
        user_input = super().get_input()

        return int(user_input)
    
    def custom_function_inputs(self, inputs_node, variable_map):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputs_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputs_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputs_node.dict["args"][0], variable_map))
        
        user_input = super().get_input()

        return str(user_input)
    
    def custom_function_int(self, convert_node, variable_map):

        value = self.evaluate_expression(convert_node.dict["expr"], variable_map)
        value_type = type(value)

        if value_type == int:
            return value
        elif value_type == str:
            try:
                return int(value)
            except:
                super().error(ErrorType.TYPE_ERROR, "Invalid conversion from string to int")
        elif value_type == bool:
            if value == True:
                return 1
            else:
                return 0
        elif isinstance(value, Object) or value is NIL or value is VOID:  
            super().error(ErrorType.TYPE_ERROR, "Invalid conversion of object to int")


    def custom_function_str(self, convert_node, variable_map):

        value = self.evaluate_expression(convert_node.dict["expr"], variable_map)
        value_type = type(value)

        if value_type == str:
            return value
        elif value_type == int:
            return str(value)
        elif value_type == bool:
            return str(value).lower()
        elif isinstance(value, Object) or value is NIL or value is VOID:
            super().error(ErrorType.TYPE_ERROR, "Invalid conversion of object to str")

    def custom_function_bool(self, convert_node, variable_map):

        value = self.evaluate_expression(convert_node.dict["expr"], variable_map)
        value_type = type(value)

        if value_type == bool:
            return value
        elif value_type == int:
            if value == 0:
                return False
            else:
                return True
        elif value_type == str:
            if value == "":
                return False
            else:
                return True
        elif isinstance(value, Object) or value is NIL or value is VOID:    
            super().error(ErrorType.TYPE_ERROR, "Invalid conversion of object to bool")
            
    

if __name__ == "__main__":
    program = """
interface A {
  xi;
}

interface B {
  foof(A);
}

def foov(A) {
  print(A.xi);
}

def main() {
  var o;
  o = @;
  
  var myB;
  
  var oo;
  o.foof = foov;
  
  myB = oo;
  print("hi");
  myB.foof(o);
}
            """
    interpreter = Interpreter()
    interpreter.run(program)
